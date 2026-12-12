from PySide6.QtCore import QThread,Signal
class Voice(QThread):
    phrase=Signal(str); failure=Signal(str)
    def __init__(self,path): super().__init__(); self.path=path
    def run(self):
        try:
            import queue,json,sounddevice as sd
            from vosk import Model,KaldiRecognizer
            q=queue.Queue(maxsize=16)
            def callback(data,*args):
                try:q.put_nowait(bytes(data))
                except queue.Full:pass
            rec=KaldiRecognizer(Model(self.path),16000)
            with sd.RawInputStream(samplerate=16000,blocksize=4000,dtype='int16',channels=1,callback=callback):
                while not self.isInterruptionRequested():
                    try:b=q.get(timeout=.2)
                    except queue.Empty:continue
                    if rec.AcceptWaveform(b): self.phrase.emit(json.loads(rec.Result()).get('text',''))
        except Exception as e:self.failure.emit(str(e))
