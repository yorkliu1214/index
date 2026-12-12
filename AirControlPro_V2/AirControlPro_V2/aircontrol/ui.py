import time,ctypes,sys
from collections import deque
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QPixmap,QPainter,QPen,QColor,QShortcut,QKeySequence
from .logic import ratio,map_cursor
from .advanced import Filter,Pinch,Classifier,gesture_name
from .store import Store
from .vision import Vision
from .voice import Voice
STYLE='''QWidget{background:#0b1220;color:#e2e8f0;font:14px "Segoe UI"} QLabel{background:transparent} QFrame#panel{background:#131f32;border:1px solid #293b53;border-radius:12px} QPushButton{background:#234b83;border:0;border-radius:7px;padding:10px} QPushButton:hover{background:#3267a7} QPushButton:disabled{color:#64748b;background:#182436} QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QListWidget{background:#101b2c;border:1px solid #34465e;border-radius:6px;padding:6px} QListWidget::item{padding:12px} QListWidget::item:selected{background:#234b83}'''
class Plot(QWidget):
    def __init__(self):super().__init__(); self.values=deque(maxlen=120); self.setMinimumHeight(240)
    def paintEvent(self,e):
        p=QPainter(self); p.fillRect(self.rect(),QColor('#101b2c')); w=self.width(); h=self.height(); p.setPen(QColor('#64748b'))
        for i in range(5):
            y=20+i*(h-40)/4;p.drawLine(40,int(y),w-10,int(y));p.drawText(2,int(y),str(100-i*25))
        for j,color in enumerate(('#38bdf8','#a78bfa','#34d399','#fbbf24')):
            p.setPen(QPen(QColor(color),2)); pts=list(self.values)
            for i in range(1,len(pts)):
                def xy(k):return int(40+k*(w-50)/119),int(h-20-min(100,max(0,pts[k][j]))*(h-40)/100)
                p.drawLine(*xy(i-1),*xy(i))
class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('AirControl Pro 2.0 | Interaction Studio'); self.resize(1250,820); self.setStyleSheet(STYLE)
        self.worker=None; self.voice=None; self.mouse=None; self.dragging=False; self.filter=Filter(); self.pinch=Pinch(); self.store=Store(); self.model=Classifier(); self.points=[]; self.last_qr=''; self.last_stamp=0; self.last_stats=0; self.last_scroll=0; self.scroll_y=None; self.key_hover=None; self.hover_since=0; self.key_fired=False
        root=QWidget(); self.setCentralWidget(root); outer=QHBoxLayout(root); outer.setContentsMargins(18,18,18,18)
        nav=QVBoxLayout(); outer.addLayout(nav); brand=QLabel('AIRCONTROL\nPRO / 02'); brand.setStyleSheet('font-size:26px;font-weight:800;color:#60a5fa'); nav.addWidget(brand)
        self.nav=QListWidget(); self.nav.setFixedWidth(190); self.nav.addItems(['01  控制中心','02  虛擬鍵盤','03  多媒體 / 簡報','04  AI 手勢訓練','05  效能分析','06  系統設定']); nav.addWidget(self.nav); nav.addWidget(QLabel('Ctrl + Alt + F12\n全域緊急停止 (Windows)'))
        body=QVBoxLayout(); outer.addLayout(body,1); bar=QHBoxLayout(); body.addLayout(bar); self.index=QSpinBox(); self.index.setRange(0,9); self.start=QPushButton('啟動鏡頭'); self.stop=QPushButton('緊急停止 / ESC'); self.arm=QCheckBox('啟用系統控制'); self.arm.setEnabled(False); self.mode=QComboBox(); self.mode.addItems(['左鍵','右鍵','雙擊','拖曳','滾輪','簡報下一頁','簡報上一頁','音量增加','音量降低','播放 / 暫停'])
        for x in [self.index,self.start,self.stop,self.arm,self.mode]:bar.addWidget(x)
        self.status=QLabel('STANDBY / 安全預覽'); body.addWidget(self.status); self.pages=QStackedWidget(); body.addWidget(self.pages,1); self.nav.currentRowChanged.connect(self.change_page)
        page,lay=self.page('LIVE / 即時視覺'); row=QHBoxLayout(); lay.addLayout(row,1); self.preview=QLabel('CAMERA OFFLINE'); self.preview.setAlignment(Qt.AlignCenter); self.preview.setMinimumSize(480,300); self.preview.setStyleSheet('background:#050a13;border-radius:12px'); row.addWidget(self.preview,3); side=QVBoxLayout(); row.addLayout(side,1); self.metrics=QLabel('等待影像'); self.metrics.setStyleSheet('font-size:18px;color:#67e8f9'); side.addWidget(self.metrics); self.qr=QLabel('QR —'); self.qr.setWordWrap(True); self.qr.setTextFormat(Qt.PlainText); side.addWidget(self.qr); self.log=QPlainTextEdit(); self.log.setReadOnly(True); side.addWidget(self.log,1)
        page,lay=self.page('隔空鍵盤 / 停留 0.8 秒選字'); self.text=QLineEdit(); lay.addWidget(self.text); self.keys=[]; grid=QGridLayout(); lay.addLayout(grid); chars=list('1234567890QWERTYUIOPASDFGHJKLZXCVBNM')+['SPACE','DEL'];
        for i,ch in enumerate(chars):
            b=QPushButton(ch); b.setMinimumHeight(48); b.clicked.connect(lambda checked=False,c=ch:self.type_key(c)); grid.addWidget(b,i//10,i%10); self.keys.append(b)
        self.copy=QPushButton('複製文字'); self.copy.clicked.connect(lambda:QApplication.clipboard().setText(self.text.text())); lay.addWidget(self.copy); lay.addStretch()
        page,lay=self.page('媒體與簡報 / 選擇上方控制模式'); lay.addWidget(QLabel('啟用控制後，以捏合觸發所選指令。語音使用英文離線模型。')); self.voicepath=QLineEdit(); self.voicepath.setPlaceholderText('Vosk 模型資料夾'); lay.addWidget(self.voicepath); b=QPushButton('選擇模型'); b.clicked.connect(lambda:self.voicepath.setText(QFileDialog.getExistingDirectory(self,'模型資料夾'))); lay.addWidget(b); b=QPushButton('啟動 / 停止語音'); b.clicked.connect(self.toggle_voice); lay.addWidget(b); self.voice_status=QLabel('語音未啟動'); lay.addWidget(self.voice_status); lay.addStretch()
        page,lay=self.page('AI LAB / 自訂手勢分類'); self.label=QLineEdit(); self.label.setPlaceholderText('手勢名稱'); lay.addWidget(self.label); b=QPushButton('擷取目前單手樣本'); b.clicked.connect(self.capture_sample); lay.addWidget(b); self.training=QLabel(''); lay.addWidget(self.training); lay.addWidget(QLabel('每類建議至少 20 筆不同角度樣本；最近鄰分類僅顯示名稱，不自動執行指令。')); lay.addStretch()
        page,lay=self.page('PERFORMANCE / 即時效能'); lay.addWidget(QLabel('青 FPS　紫 延遲 ms　綠 CPU %　黃 RAM %（圖表上限 100）')); self.plot=Plot(); lay.addWidget(self.plot,1); self.stats=QLabel('—'); lay.addWidget(self.stats)
        page,lay=self.page('SETTINGS / 控制參數'); self.low=self.spin(lay,'捏合觸發',.28,.05,.40); self.high=self.spin(lay,'捏合解除',.42,.41,.9); self.alpha=self.spin(lay,'平滑反應',.25,.05,1); self.sensitivity=self.spin(lay,'游標靈敏度',1,.5,2); lay.addStretch()
        self.start.clicked.connect(self.begin); self.stop.clicked.connect(self.stop_all); self.arm.toggled.connect(self.toggle_control); self.mode.currentIndexChanged.connect(self.reset_control); self.shortcut=QShortcut(QKeySequence('Esc'),self); self.shortcut.activated.connect(self.stop_all); self.nav.setCurrentRow(0); self.refresh_log(); self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(25)
        self.hotkey=False
    def page(self,title):
        p=QWidget(); l=QVBoxLayout(p); t=QLabel(title); t.setStyleSheet('font-size:23px;font-weight:bold;color:#93c5fd'); l.addWidget(t); self.pages.addWidget(p); return p,l
    def spin(self,l,name,value,lo,hi):
        l.addWidget(QLabel(name)); s=QDoubleSpinBox(); s.setRange(lo,hi); s.setSingleStep(.01); s.setValue(value); l.addWidget(s); return s
    def refresh_log(self):self.log.setPlainText('\n'.join(' | '.join(r) for r in self.store.recent()))
    def record_event(self,k,d):self.store.add(k,d); self.refresh_log()
    def change_page(self,i):self.reset_control(); self.pages.setCurrentIndex(i)
    def reset_control(self,*args):
        if self.dragging and self.mouse:
            try:
                self.mouse.FAILSAFE=False; self.mouse.mouseUp()
            finally:self.mouse.FAILSAFE=True; self.dragging=False
        self.filter.reset(); self.pinch.reset(); self.scroll_y=None; self.key_hover=None
    def toggle_control(self,on):
        self.reset_control()
        if on:
            try:import pyautogui; self.mouse=pyautogui; self.mouse.FAILSAFE=True; self.mouse.PAUSE=0
            except Exception as e:self.arm.setChecked(False); self.status.setText(str(e))
        else:self.mouse=None
    def begin(self):
        if self.worker:return
        self.worker=Vision(self.index.value()); self.worker.error.connect(self.fail); self.worker.finished.connect(self.camera_finished); self.worker.start(); self.start.setEnabled(False); self.arm.setEnabled(True); self.record_event('camera','start')
    def stop_all(self):
        self.arm.setChecked(False); self.arm.setEnabled(False)
        if self.worker:self.worker.requestInterruption()
        if self.voice:self.voice.requestInterruption()
        self.status.setText('STOP / 控制已解除')
    def fail(self,msg):self.stop_all(); self.status.setText(msg); self.record_event('error',msg)
    def camera_finished(self):
        self.arm.setChecked(False); self.arm.setEnabled(False); self.worker.deleteLater(); self.worker=None; self.start.setEnabled(True); self.preview.clear(); self.preview.setText('CAMERA OFFLINE'); self.points=[]; self.record_event('camera','stop')
    def type_key(self,ch):
        if ch=='DEL':self.text.setText(self.text.text()[:-1])
        else:self.text.setText(self.text.text()+(' ' if ch=='SPACE' else ch))
    def capture_sample(self):
        try:self.model.add(self.label.text(),self.points); self.training.setText(f'已儲存 {len(self.model.samples)} 筆')
        except Exception as e:self.training.setText(str(e))
    def toggle_voice(self):
        if self.voice:self.voice.requestInterruption(); return
        self.voice=Voice(self.voicepath.text()); self.voice.phrase.connect(self.voice_command); self.voice.failure.connect(self.voice_status.setText); self.voice.finished.connect(self.voice_finished); self.voice.start(); self.voice_status.setText('語音啟動中')
    def voice_finished(self):self.voice.deleteLater(); self.voice=None
    def voice_command(self,text):
        self.voice_status.setText(text)
        if text=='stop':self.stop_all(); return
        commands={'next slide':'right','previous slide':'left','volume up':'volumeup','volume down':'volumedown','play pause':'playpause'}
        if self.mouse and text in commands:
            try:self.mouse.press(commands[text]); self.record_event('voice',text)
            except Exception as e:self.fail(str(e))
    def tick(self):
        if sys.platform=='win32':
            u=ctypes.windll.user32; pressed=all(u.GetAsyncKeyState(k)&0x8000 for k in (0x11,0x12,0x7B))
            if pressed and not self.hotkey:self.stop_all()
            self.hotkey=pressed
        if not self.worker or self.worker.isInterruptionRequested():return
        latest=self.worker.latest
        if not latest or latest[1]['stamp']==self.last_stamp:
            if time.monotonic()-self.last_stamp>.4:self.reset_control(); self.points=[]
            return
        img,d=latest; self.last_stamp=d['stamp']; self.points=d['hands'][0] if len(d['hands'])==1 else []; p=self.points; r=ratio(p) if p else 0; name=gesture_name(p); custom=self.model.predict(p); pose=d['pose']; self.metrics.setText(f"FPS {d['fps']:.1f}\nHANDS {len(d['hands'])}\nPINCH {r:.2f}\n{name}\nAI {custom}\nFACE {'TRACKED' if d['head'] else '—'}\nPOSE {tuple(round(x,1) for x in pose) if pose else '—'}"); self.preview.setPixmap(QPixmap.fromImage(img).scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation)); self.qr.setText('QR '+(d['qr'][:300] or '—')); self.status.setText('LIVE / '+('控制啟用' if self.mouse else '安全預覽'))
        if d['qr'] and d['qr']!=self.last_qr:self.record_event('QR',d['qr'][:300])
        self.last_qr=d['qr']; now=time.monotonic()
        if now-self.last_stats>.25:
            import psutil
            cpu=psutil.cpu_percent(); ram=psutil.virtual_memory().percent; self.plot.values.append((d['fps'],d['ms'],cpu,ram)); self.plot.update(); self.stats.setText(f"FPS {d['fps']:.1f} | {d['ms']:.1f} ms | CPU {cpu:.1f}% | RAM {ram:.1f}%"); self.last_stats=now
        if not p or now-d['stamp']>.4:self.reset_control(); return
        pos=self.filter.update(map_cursor(p[8]),self.alpha.value()); action=self.pinch.update(r,self.low.value(),self.high.value())
        if not self.mouse:return
        try:
            if self.pages.currentIndex()==1:
                i=min(len(self.keys)-1,int(pos[1]*4)*10+min(9,int(pos[0]*10))); b=self.keys[i]
                if i!=self.key_hover:self.key_hover=i; self.hover_since=now; self.key_fired=False
                for k,key in enumerate(self.keys):key.setStyleSheet('background:#0e7490' if k==i else '')
                if not self.key_fired and now-self.hover_since>.8:b.click(); self.key_fired=True
                return
            mode=self.mode.currentIndex(); w,h=self.mouse.size(); x,y=[max(0,min(1,.5+(v-.5)*self.sensitivity.value())) for v in pos]
            if mode<4:self.mouse.moveTo(int(10+x*(w-21)),int(10+y*(h-21)))
            if mode==4 and self.pinch.down:
                if self.scroll_y is not None and now-self.last_scroll>.12 and abs(y-self.scroll_y)>.035:self.mouse.scroll(2 if y<self.scroll_y else -2); self.last_scroll=now; self.scroll_y=y
                elif self.scroll_y is None:self.scroll_y=y
            else:self.scroll_y=None
            if action=='press':
                if mode==0:self.mouse.click()
                elif mode==1:self.mouse.rightClick()
                elif mode==2:self.mouse.doubleClick(interval=.1)
                elif mode==3:self.mouse.mouseDown(); self.dragging=True
                elif mode>=5:self.mouse.press(['right','left','volumeup','volumedown','playpause'][mode-5])
                self.record_event('gesture',self.mode.currentText())
            if action=='release' and self.dragging:self.mouse.mouseUp(); self.dragging=False
        except Exception as e:self.fail(str(e))
    def closeEvent(self,e):
        self.stop_all()
        if any(w and not w.wait(3000) for w in (self.worker,self.voice)):e.ignore(); return
        e.accept()
