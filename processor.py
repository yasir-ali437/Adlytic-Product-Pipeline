import time
import cv2
from modules import ModuleUtils
from collections import OrderedDict
from enums import COLOR as cl, GENERAL as gnrl
from memory import Memory
#from helper import Helper as hlp
#from objects import Objects as obj
from logger import log
import yaml as yaml

class StreamProcessor:

    def __init__(self, stream_id, cid, cam_features, is_inside_count):
        print("Creating StreamProcessor Object")
        self.data           = Memory.get_instance().get_stream_data(stream_id) # BlackBoard
        self.stream_id      = stream_id
        self.current_cid    = cid

        self.camera_features = cam_features
        self.data[gnrl.IS_INSIDE] = is_inside_count

        self.modules        = self._attach_modules()
        self.data[gnrl.FRAME_COUNT] = 0

        print(cl.OKGREEN + str(self.modules) + cl.ENDC)
        print("Created StreamProcessor Object")

    def __del__(self):
        print("Destroying processor CAP...")
        self.data.get("VIDEOCAPTURE").release()
        print("Destroying processor MEMORY...")
        cv2.destroyAllWindows()
        del self.data
        print("Destroyed Processor...")

    def _attach_modules(self):
        # Read the modules to run from the yaml file
        modules = OrderedDict() # Ordered Dict to ensure modules run sequentially

        with open("./config.yaml") as f:
            headers = yaml.load_all(f, Loader=yaml.FullLoader)

            for header in headers:
                header_value = header['modules_to_run']

                # If camera features specified, then add to modules to run accordingly
                if self.camera_features is not None:
                    if self.camera_features["footfall"] and self.camera_features["age"] and self.camera_features["gender"]:
                        header_value.append("ENTRY_EXIT_GENDER_AGE")
                        #header_value.append("ENTRY_EXIT")

                    if self.camera_features["dwell_time"]:
                        header_value.append("DWELL_TIME")

                    if self.camera_features["heatmap"]:
                        header_value.append("HEATMAP")

                for module_name in header_value:
                    module = ModuleUtils.get_module(module_name, self.stream_id)
                    modules[module_name] = module
        return modules

    def process(self, video_timestamp):
        log("Pipeline").info("Starting Stream Processing")
        print("Starting Stream Processing")

        stream_obj          = self.data.get("VIDEOCAPTURE")

        print("Video timestamp in process: ", video_timestamp)
        self.data[gnrl.VIDEO_TIMESTAMP] = video_timestamp

        # Reset frame counter for new video
        self.data[gnrl.FRAME_COUNT] = 0

        self.data[gnrl.CID] = self.current_cid

        while(stream_obj.isOpened()):
            t0 = time.time()
            ret, frame = stream_obj.read()
            
            if not ret:
                print("Frame not found")
                cv2.destroyAllWindows()
                return -1

            self.data[gnrl.CURRENT_FRAME] = frame

            for module_name, module in self.modules.items():
                module.apply()
                
            # Transfer the data from self.data[gnrl.DATA] to self.data[gnrl.QUEUE]
            list(map(self.data[gnrl.QUEUE].put, self.data[gnrl.DATA]))
            
            # Reset the data in memory and transfering the data to queue
            self.data[gnrl.DATA] = []

            # Uncomment before deployment
            print("FPS: ", 1/(time.time()-t0))

        cv2.destroyAllWindows()