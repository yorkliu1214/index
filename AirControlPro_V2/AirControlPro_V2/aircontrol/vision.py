import cv2, mediapipe as mp
import time
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage
class Vision(QThread):
    frame=Signal(QImage,object); error=Signal(str)
    def __init__(self,index=0): super().__init__(); self.index=index; self.latest=None
    def run(self):
        cap=None
        try:
            cap=cv2.VideoCapture(self.index)
            if not cap.isOpened(): raise RuntimeError('無法開啟鏡頭，請檢查權限或鏡頭編號')
            cap.set(3,960); cap.set(4,540)
            qr=cv2.QRCodeDetector(); last=time.monotonic(); fps=0.; code=''; n=0
            with mp.solutions.hands.Hands(max_num_hands=2,min_detection_confidence=.65,min_tracking_confidence=.65) as hands, mp.solutions.face_mesh.FaceMesh(max_num_faces=1,refine_landmarks=True) as face:
                while not self.isInterruptionRequested():
                    started=time.perf_counter(); ok,img=cap.read()
                    if not ok: raise RuntimeError('鏡頭讀取失敗')
                    img=cv2.flip(img,1); rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB); h,w=img.shape[:2]; result=hands.process(rgb); f=face.process(rgb); points=[]; head=None; pose=None
                    for hand in result.multi_hand_landmarks or []:
                        mp.solutions.drawing_utils.draw_landmarks(img,hand,mp.solutions.hands.HAND_CONNECTIONS)
                        points.append([(p.x,p.y) for p in hand.landmark])
                    if f.multi_face_landmarks:
                        lm=f.multi_face_landmarks[0].landmark; head=(lm[1].x,lm[1].y)
                        import numpy as np
                        ids=[1,152,33,263,61,291]
                        model=np.array([(0,0,0),(0,63,-12),(-43,-32,-26),(43,-32,-26),(-28,28,-24),(28,28,-24)],dtype=float)
                        image=np.array([(lm[i].x*w,lm[i].y*h) for i in ids],dtype=float)
                        camera=np.array([[w,0,w/2],[0,w,h/2],[0,0,1]],dtype=float)
                        success,rv,tv=cv2.solvePnP(model,image,camera,np.zeros(4),flags=cv2.SOLVEPNP_ITERATIVE)
                        if success: pose=cv2.RQDecomp3x3(cv2.Rodrigues(rv)[0])[0]
                        for i in (1,33,263,468,473): cv2.circle(img,(int(lm[i].x*w),int(lm[i].y*h)),4,(255,200,0),-1)
                    n+=1
                    if n%5==1:
                        # Decode unmirrored image so ordinary QR codes remain readable.
                        code, corners,_=qr.detectAndDecode(cv2.flip(img,1))
                        if corners is not None:
                            corners=corners.reshape(-1,2); corners[:,0]=w-1-corners[:,0]; cv2.polylines(img,[corners.astype('int32')],True,(0,255,140),2)
                    now=time.monotonic(); fps=.85*fps+.15/max(now-last,1e-6); last=now
                    cv2.rectangle(img,(int(.15*w),int(.15*h)),(int(.85*w),int(.85*h)),(180,120,50),1)
                    rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB); q=QImage(rgb.data,w,h,rgb.strides[0],QImage.Format.Format_RGB888).copy()
                    self.latest=(q,{'hands':points,'head':head,'qr':code,'fps':fps,'pose':pose,'ms':(time.perf_counter()-started)*1000,'stamp':time.monotonic()})
        except Exception as e: self.error.emit(str(e))
        finally:
            if cap is not None: cap.release()
