import threading
from threading import Lock
import time
import cv2

class Camera:
    last_frame = None
    last_ready = None
    lock = Lock()

    def __init__(self, rtsp_link):
        capture = cv2.VideoCapture(rtsp_link, cv2.CAP_GSTREAMER)
        thread = threading.Thread(target=self.rtsp_cam_buffer, args=(capture,), name="rtsp_read_thread")
        thread.daemon = True
        thread.start()

    def rtsp_cam_buffer(self, capture):
        while True:
            time.sleep(0.01)
            with self.lock:
                self.last_ready, self.last_frame = capture.read()


    def read(self):
        if (self.last_ready is not None) and (self.last_frame is not None):
            return True, self.last_frame.copy()
        else:
            return False, None