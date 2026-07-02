# --- AWAL FILE globals.py ---

from typing import List, Dict, Any

# Data Pemetaan Wajah
source_target_map: List[Dict[str, Any]] = [] # Menyimpan peta detail untuk pemrosesan gambar/video
simple_map: Dict[str, Any] = {}             # Menyimpan peta yang disederhanakan (embedding/wajah) untuk mode live/sederhana

# Jalur File
source_path: str | None = None
target_path: str | None = None
output_path: str | None = None

# Opsi Pemrosesan
frame_processors: List[str] = []
keep_fps: bool = True
keep_audio: bool = True
keep_frames: bool = False
many_faces: bool = False         # Proses semua wajah yang terdeteksi dengan sumber default
map_faces: bool = False          # Gunakan source_target_map atau simple_map untuk penukaran spesifik
poisson_blend: bool = False      # Aktifkan Poisson Blending untuk penukaran wajah yang lebih halus
color_correction: bool = False   # Aktifkan koreksi warna (tergantung implementasi)
nsfw_filter: bool = False

# Opsi Output Video
video_encoder: str | None = None
video_quality: int | None = None # Biasanya nilai CRF atau bitrate

# Opsi Mode Live
live_mirror: bool = False
live_resizable: bool = True
show_fps: bool = False

# Konfigurasi Sistem
max_memory: int | None = None        # Batas memori dalam GB
execution_providers: List[str] = []  # contoh: ['CUDAExecutionProvider', 'CPUExecutionProvider']
execution_threads: int | None = None # Jumlah thread untuk eksekusi CPU
headless: bool | None = None         # Jalankan tanpa UI?
log_level: str = "error"             # Level logging (contoh: 'debug', 'info', 'warning', 'error')

# Toggle UI Prosesor Wajah
fp_ui: Dict[str, bool] = {"face_enhancer": False, "face_enhancer_gpen256": False, "face_enhancer_gpen512": False}

# Opsi Khusus Face Swapper
opacity: float = 1.0              # Faktor blend untuk wajah yang ditukar (0.0-1.0)
sharpness: float = 0.0            # Peningkatan ketajaman untuk wajah yang ditukar (0.0-1.0+)

# Opsi Masker Mulut
mouth_mask: bool = False           # Aktifkan masking/pasting area mulut
show_mouth_mask_box: bool = False  # Visualisasikan area masker mulut (untuk debugging)
mask_feather_ratio: int = 12       # Penyebut untuk perhitungan feathering (lebih tinggi = feather lebih kecil)
mouth_mask_size: float = 0.0       # Ukuran masker mulut (0-100; 0=mati, 100=mulut hingga dagu)

# --- MULAI: Ditambahkan untuk Interpolasi Frame ---
enable_interpolation: bool = True # Toggle penghalusan temporal
interpolation_weight: float = 0  # Bobot blend untuk frame saat ini (0.0-1.0). Lebih rendah=lebih halus.
# --- AKHIR: Ditambahkan untuk Interpolasi Frame ---

# --- AKHIR FILE globals.py ---

import threading
dml_lock = threading.Lock()
