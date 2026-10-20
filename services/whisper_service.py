"""
Preload faster-whisper — transcriere locală, fără costuri per-request și fără
să trimitem audio către servicii externe. Modelul e încărcat o singură dată la
pornirea serverului (vezi lifespan din main.py) și ținut cald în app.state.whisper.
"""
import logging
import os
import site
from pathlib import Path

from faster_whisper import WhisperModel

from config import settings

logger = logging.getLogger("whisper_service")


def _adauga_directoare_cuda_dll() -> None:
    """Pachetele pip nvidia-cublas-cu12 / nvidia-cudnn-cu12 aduc DLL-urile CUDA
    necesare fără instalarea CUDA Toolkit complet. `os.add_dll_directory()` NU e
    suficient pentru ctranslate2 (biblioteca native nu respectă extended DLL search
    path-ul pe Windows) — trebuie prepend-uite explicit în variabila PATH.
    """
    if os.name != "nt":
        return  # relevant doar pe Windows

    directoare_gasite = []
    for site_dir in [*site.getsitepackages(), site.getusersitepackages()]:
        for subdir in ("nvidia/cublas/bin", "nvidia/cudnn/bin", "nvidia/cuda_nvrtc/bin"):
            candidate = Path(site_dir) / subdir
            if candidate.is_dir():
                directoare_gasite.append(str(candidate))
                try:
                    os.add_dll_directory(str(candidate))
                except OSError:
                    pass

    if directoare_gasite:
        os.environ["PATH"] = os.pathsep.join(directoare_gasite) + os.pathsep + os.environ.get("PATH", "")


_adauga_directoare_cuda_dll()


def _cuda_disponibil() -> bool:
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def _valideaza_inferenta(model: WhisperModel) -> None:
    """Un GPU detectat nu garantează că inferența chiar funcționează — cuBLAS/cuDNN
    lipsă trec de get_cuda_device_count() dar pică la primul calcul real. Testăm cu
    1 secundă de liniște, ca să prindem problema acum, nu la primul request al userului."""
    import numpy as np

    segments, _info = model.transcribe(np.zeros(16000, dtype=np.float32), language="ro")
    list(segments)  # forțează generatorul să ruleze efectiv inferența


def load_whisper_model() -> WhisperModel:
    """Detectează hardware-ul disponibil și încarcă modelul Whisper corespunzător.
    CUDA + float16 dacă GPU-ul chiar poate rula inferență; altfel CPU + float32
    (mereu funcțional, fără dependențe native suplimentare)."""
    model_size = settings.whisper_model_size

    if _cuda_disponibil():
        try:
            logger.info("Încarc modelul Whisper '%s' pe CUDA (float16)...", model_size)
            model = WhisperModel(model_size, device="cuda", compute_type="float16")
            _valideaza_inferenta(model)
            return model
        except Exception:
            logger.warning(
                "GPU detectat dar inferența CUDA a eșuat (cuBLAS/cuDNN lipsă?) — revin la CPU.",
                exc_info=True,
            )

    logger.info("Încarc modelul Whisper '%s' pe CPU (float32)...", model_size)
    return WhisperModel(model_size, device="cpu", compute_type="float32")


def transcribe_audio(
    model: WhisperModel, file_path: str, language: str = "ro", beam_size: int = 5
) -> str:
    """Rulează transcrierea (operație blocantă — apeleaz-o din asyncio.to_thread)."""
    segments, _info = model.transcribe(file_path, language=language, beam_size=beam_size)
    return " ".join(segment.text.strip() for segment in segments).strip()
