"""Captura o áudio de UM processo (e dos seus filhos) pelo "process loopback" do Windows.

Só ctypes. Requer Windows 10 2004 ou mais novo. Use tudo na mesma thread.
Referência: exemplo "ApplicationLoopback" da Microsoft.
"""
from __future__ import annotations

import ctypes
import uuid
from ctypes import POINTER, byref, c_void_p

import numpy as np

SR = 16000
HRESULT = ctypes.c_int32  # conferido à mão, para mostrar o código do erro
DWORD = UINT32 = ctypes.c_uint32
WORD = ctypes.c_uint16
ULONG = ctypes.c_uint32
REFERENCE_TIME = ctypes.c_int64

_DEVICE = "VAD\\Process_Loopback"
_VT_BLOB = 65
_FLAGS = 0x00020000 | 0x00040000 | 0x80000000 | 0x08000000  # loopback, evento, conversão de formato
_SILENT = 0x2
_E_NOINTERFACE = -2147467262  # 0x80004002


class GUID(ctypes.Structure):
    _fields_ = [("b", ctypes.c_ubyte * 16)]

    def __init__(self, text: str = None):
        super().__init__()
        if text:
            self.b[:] = uuid.UUID(text).bytes_le


IID_IUnknown = GUID("00000000-0000-0000-C000-000000000046")
IID_IAgileObject = GUID("94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90")
IID_Handler = GUID("41D949AB-9862-444A-80F6-C261334DA5EB")
IID_IAudioClient = GUID("1CB9AD4C-DBFA-4C32-B178-C2F568A703B2")
IID_IAudioCaptureClient = GUID("C8ADBD64-E71E-48A0-A4DE-185C395CD317")


class _ActivationParams(ctypes.Structure):
    _fields_ = [("ActivationType", ctypes.c_int), ("TargetProcessId", DWORD), ("ProcessLoopbackMode", ctypes.c_int)]


class _Blob(ctypes.Structure):
    _fields_ = [("cbSize", ULONG), ("pBlobData", c_void_p)]


class _PropVariant(ctypes.Structure):
    _fields_ = [("vt", WORD), ("r1", WORD), ("r2", WORD), ("r3", WORD), ("blob", _Blob)]


class _WaveFormat(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("wFormatTag", WORD), ("nChannels", WORD), ("nSamplesPerSec", DWORD), ("nAvgBytesPerSec", DWORD),
                ("nBlockAlign", WORD), ("wBitsPerSample", WORD), ("cbSize", WORD)]


def _check(hr: int, what: str) -> None:
    if hr < 0:
        raise OSError(f"{what} falhou (0x{hr & 0xFFFFFFFF:08X})")


def _call(obj: c_void_p, index: int, argtypes: tuple, *args) -> int:
    """Chama o método `index` da vtable de um objeto COM."""
    vtbl = ctypes.cast(obj, POINTER(POINTER(c_void_p))).contents
    proto = ctypes.WINFUNCTYPE(HRESULT, c_void_p, *argtypes)
    return proto(vtbl[index])(obj, *args)


def _release(obj: c_void_p) -> None:
    if obj:
        _call(obj, 2, ())


class _CompletionHandler:
    """IActivateAudioInterfaceCompletionHandler + IAgileObject, implementado em Python."""

    def __init__(self, event: int):
        W = ctypes.WINFUNCTYPE

        def query(this, riid, out):
            wanted = bytes(riid.contents.b)
            if wanted in (bytes(IID_IUnknown.b), bytes(IID_IAgileObject.b), bytes(IID_Handler.b)):
                out[0] = this
                return 0
            out[0] = None
            return _E_NOINTERFACE

        def completed(this, operation):
            ctypes.windll.kernel32.SetEvent(c_void_p(event))
            return 0

        self._funcs = (
            W(HRESULT, c_void_p, POINTER(GUID), POINTER(c_void_p))(query),
            W(ULONG, c_void_p)(lambda this: 1),  # a vida do objeto é controlada pelo Python
            W(ULONG, c_void_p)(lambda this: 1),
            W(HRESULT, c_void_p, c_void_p)(completed),
        )
        self._vtbl = (c_void_p * 4)(*[ctypes.cast(f, c_void_p) for f in self._funcs])
        self._obj = c_void_p(ctypes.addressof(self._vtbl))
        self.pointer = c_void_p(ctypes.addressof(self._obj))


# Se o Windows não responder, o objeto precisa continuar vivo.
_abandoned: list = []


class ProcessLoopback:
    def __init__(self, pid: int):
        self.pid = pid
        self._client = c_void_p()
        self._capture = c_void_p()
        self._event = None
        k32 = ctypes.windll.kernel32
        k32.CreateEventW.restype = c_void_p
        self._k32 = k32

    def __enter__(self) -> "ProcessLoopback":
        try:
            self._open()
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def _activate(self) -> None:
        params = _ActivationParams(1, self.pid, 0)  # 1 = process loopback; 0 = inclui a árvore de processos
        prop = _PropVariant(vt=_VT_BLOB, blob=_Blob(ctypes.sizeof(params), ctypes.addressof(params)))
        done = self._k32.CreateEventW(None, True, False, None)
        handler = _CompletionHandler(done)
        operation = c_void_p()
        activate = ctypes.windll.Mmdevapi.ActivateAudioInterfaceAsync
        activate.restype = HRESULT
        activate.argtypes = [ctypes.c_wchar_p, POINTER(GUID), POINTER(_PropVariant), c_void_p, POINTER(c_void_p)]
        _check(activate(_DEVICE, byref(IID_IAudioClient), byref(prop), handler.pointer, byref(operation)),
               "ActivateAudioInterfaceAsync")
        if self._k32.WaitForSingleObject(c_void_p(done), 5000) != 0:
            _abandoned.append((handler, operation))
            raise OSError("O Windows não respondeu ao pedido de captura")
        try:
            result, unknown = HRESULT(), c_void_p()
            _check(_call(operation, 3, (POINTER(HRESULT), POINTER(c_void_p)), byref(result), byref(unknown)),
                   "GetActivateResult")
            _check(result.value, "Ativação da captura")
            self._client = unknown  # pedimos IAudioClient na ativação
        finally:
            _release(operation)
            self._k32.CloseHandle(c_void_p(done))
            _abandoned.append(handler)  # poucos bytes; evita liberar algo que o COM ainda use

    def _open(self) -> None:
        self._activate()
        fmt = _WaveFormat(1, 1, SR, SR * 2, 2, 16, 0)  # PCM 16 bits, mono, 16 kHz
        _check(_call(self._client, 3, (ctypes.c_int, DWORD, REFERENCE_TIME, REFERENCE_TIME, POINTER(_WaveFormat), c_void_p),
                     0, _FLAGS, 2_000_000, 0, byref(fmt), None), "IAudioClient.Initialize")
        self._event = self._k32.CreateEventW(None, False, False, None)
        _check(_call(self._client, 13, (c_void_p,), self._event), "SetEventHandle")
        _check(_call(self._client, 14, (POINTER(GUID), POINTER(c_void_p)),
                     byref(IID_IAudioCaptureClient), byref(self._capture)), "GetService")
        _check(_call(self._client, 10, ()), "IAudioClient.Start")

    def read(self, timeout_ms: int = 50) -> np.ndarray:
        """Espera até `timeout_ms` e devolve o que chegou (float32 mono). Vazio se o processo está calado."""
        self._k32.WaitForSingleObject(c_void_p(self._event), timeout_ms)
        parts = []
        while True:
            size = UINT32()
            _check(_call(self._capture, 5, (POINTER(UINT32),), byref(size)), "GetNextPacketSize")
            if not size.value:
                break
            data, frames, flags = c_void_p(), UINT32(), DWORD()
            _check(_call(self._capture, 3, (POINTER(c_void_p), POINTER(UINT32), POINTER(DWORD), c_void_p, c_void_p),
                         byref(data), byref(frames), byref(flags), None, None), "GetBuffer")
            if flags.value & _SILENT:
                parts.append(np.zeros(frames.value, np.float32))
            else:
                raw = ctypes.string_at(data, frames.value * 2)
                parts.append(np.frombuffer(raw, np.int16).astype(np.float32) / 32768)
            _check(_call(self._capture, 4, (UINT32,), frames.value), "ReleaseBuffer")
        return np.concatenate(parts) if parts else np.zeros(0, np.float32)

    def close(self) -> None:
        if self._client:
            _call(self._client, 11, ())  # Stop
        _release(self._capture)
        _release(self._client)
        self._capture, self._client = c_void_p(), c_void_p()
        if self._event:
            self._k32.CloseHandle(c_void_p(self._event))
            self._event = None
