import cv2
import numpy as np
import time
from typing import Optional, Tuple, Callable
import platform
import threading

# Impor library khusus Windows hanya jika sistem operasinya Windows
if platform.system() == "Windows":
    from pygrabber.dshow_graph import FilterGraph


class VideoCapturer:
    def __init__(self, device_index: int):
        self.device_index = device_index
        self.frame_callback = None
        self._current_frame = None
        self._frame_ready = threading.Event()
        self.is_running = False
        self.cap = None
        # Nilai aktual yang dilaporkan kamera setelah konfigurasi
        self.actual_width: int = 0
        self.actual_height: int = 0
        self.actual_fps: float = 0.0

        # Inisialisasi komponen khusus Windows jika sistem operasinya Windows
        if platform.system() == "Windows":
            self.graph = FilterGraph()
            # Verifikasi perangkat ada
            devices = self.graph.get_input_devices()
            if self.device_index >= len(devices):
                raise ValueError(
                    f"Indeks perangkat tidak valid {device_index}. Perangkat tersedia: {len(devices)}"
                )

    def start(self, width: int = 960, height: int = 540, fps: int = 60) -> bool:
        """Inisialisasi dan mulai pengambilan video"""
        try:
            if platform.system() == "Windows":
                # device_index berasal dari pygrabber.FilterGraph (enumerasi
                # DirectShow), jadi buka dengan DSHOW dulu untuk menjaga pemetaan.
                # MSMF dan DirectShow menghitung kamera dalam urutan berbeda,
                # membuka MSMF dengan indeks DSHOW akan memilih kamera yang salah.
                # MSMF/ANY tetap sebagai fallback untuk kamera yang tidak bisa dibuka DSHOW.
                #
                # Kirim codec + resolusi + fps sebagai parameter konstruksi (OpenCV 4.6+).
                # DSHOW mengunci format piksel saat dibuka dan mengabaikan
                # cap.set(CAP_PROP_FOURCC, ...) setelahnya — tanpa ini, DSHOW
                # fallback ke YUYV tidak terkompresi di 1080p yang dibatasi bandwidth USB ~5 fps.
                # Pengaturan MJPG saat konstruksi menegosiasikan frame terkompresi dari bacaan pertama.
                mjpg = cv2.VideoWriter_fourcc(*'MJPG')
                open_params = [
                    cv2.CAP_PROP_FOURCC, mjpg,
                    cv2.CAP_PROP_FRAME_WIDTH, width,
                    cv2.CAP_PROP_FRAME_HEIGHT, height,
                    cv2.CAP_PROP_FPS, fps,
                ]
                capture_methods = [
                    (self.device_index, cv2.CAP_DSHOW),
                    (self.device_index, cv2.CAP_MSMF),
                    (self.device_index, cv2.CAP_ANY),
                ]

                for dev_id, backend in capture_methods:
                    try:
                        self.cap = cv2.VideoCapture(dev_id, backend, open_params)
                        if self.cap.isOpened():
                            break
                        self.cap.release()
                    except Exception:
                        continue
            else:
                # Metode pengambilan untuk sistem Unix (Linux/Mac)
                self.cap = cv2.VideoCapture(self.device_index)

            if not self.cap or not self.cap.isOpened():
                raise RuntimeError("Gagal membuka kamera")

            # Juga atur via cap.set() untuk backend yang menghormati perubahan setelah dibuka
            # (MSMF, V4L2). DSHOW mengabaikan ini, tapi parameter konstruksi di atas sudah menanganinya.
            if platform.system() != "Windows":
                self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                self.cap.set(cv2.CAP_PROP_FPS, fps)

            # Baca kembali resolusi (biasanya andal)
            self.actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            # CAP_PROP_FPS tidak andal di DirectShow — sering melaporkan 30
            # bahkan saat kamera mengirimkan 60. Ukur secara empiris dengan
            # menghitung waktu serangkaian frame.
            reported_fps = self.cap.get(cv2.CAP_PROP_FPS)
            self.actual_fps = self._measure_fps(warmup=10, sample=30,
                                                fallback=reported_fps or fps)

            print(f"[VideoCapturer] {self.actual_width}x{self.actual_height} "
                  f"@ {self.actual_fps:.1f}fps (reported={reported_fps:.0f})",
                  flush=True)

            self.is_running = True
            return True

        except Exception as e:
            print(f"Failed to start capture: {str(e)}")
            if self.cap:
                self.cap.release()
            return False

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Baca frame dari kamera"""
        if not self.is_running or self.cap is None:
            return False, None

        ret, frame = self.cap.read()
        if ret:
            self._current_frame = frame
            if self.frame_callback:
                self.frame_callback(frame)
            return True, frame
        return False, None

    def release(self) -> None:
        """Hentikan pengambilan dan lepaskan sumber daya"""
        if self.is_running and self.cap is not None:
            self.cap.release()
            self.is_running = False
            self.cap = None

    def _measure_fps(self, warmup: int = 10, sample: int = 30,
                     fallback: float = 30.0) -> float:
        """Baca frame warmup+sample dan kembalikan FPS yang terukur.

        Lebih andal dibanding CAP_PROP_FPS yang sering berbohong di DirectShow.
        Membutuhkan ~0.5-1 detik saat startup tapi memberikan angka nyata
        untuk interval polling/deteksi adaptif.
        """
        try:
            for _ in range(warmup):
                self.cap.read()
            t0 = time.perf_counter()
            for _ in range(sample):
                ret, _ = self.cap.read()
                if not ret:
                    return fallback
            elapsed = time.perf_counter() - t0
            if elapsed <= 0:
                return fallback
            return sample / elapsed
        except Exception:
            return fallback

    def set_frame_callback(self, callback: Callable[[np.ndarray], None]) -> None:
        """Atur callback untuk pemrosesan frame"""
        self.frame_callback = callback
