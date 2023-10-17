import cv2
from shapely.geometry import Point, Polygon
from skill import Skill
from memory import Memory
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer

from datetime import timedelta


class Zonal_Footfall_Dwell_Module(Skill):

    def __init__(self, stream_id):

        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)
        self.dt_region = self.data[gnrl.POLYGON].get('dt')
        self.sec_id, self.dt_region, self.region_coords = self.extract_dwell_regions(self.dt_region)
        self.visualizer = Visualizer(stream_id)
        self.shrunken_polygon = None

        self.video_time_stamp = None

        self.track_id_stats = {}

        # Hardcoded dwelltime threshold
        self.dwell_threshold = 2 # Ignore tracks whose dwell time is less than 2 secs

        # Dwell threshold from API
        #self.dwell_threshold = self.dt_region[0].get('dwellThreshold')

        # video_width = 1920
        # video_height = 1080
        # size = (video_width, video_height)
        # fourcc = cv2.VideoWriter_fourcc(*'MPEG')
   
        # #self.write_video = cv2.VideoWriter('hp-kids-shoes-dwell.avi', fourcc, 25, size)
        # self.write_video = cv2.VideoWriter('random.avi', fourcc, 25, size)

    def extract_dwell_regions(self, dt_regions):

        dt_region = dt_regions[0]

        cam = dt_region.get('cam')
        sec_id = dt_region.get('sec_id')

        x_en = []
        y_en = []

        for i in cam:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        coords = []
        # Append region coordinates
        for (x, y) in zip(x_en, y_en):
            co = (int(x), int(y))
            coords.append(co)

        #coords = [(x_en[0],y_en[0]), (x_en[1], y_en[1]), (x_en[2], y_en[2]), (x_en[3], y_en[3]), (x_en[4], y_en[4]), (x_en[0],y_en[0])]

        p_en = Polygon(list(zip(x_en, y_en)))

        return sec_id, p_en, coords


    def update_dwell_stats_zonal_single_region(self, tracked_objects):

        video_fps = self.data[gnrl.VIDEO_FPS]

        dwells_to_send = []

        if self.data[gnrl.FRAME_COUNT] == 1:
            self.video_time_stamp = self.data[gnrl.VIDEO_TIMESTAMP]

        self.video_time_stamp += timedelta(seconds=(1/video_fps))

        #print("FINAL VIDEO TIMESTAMP: ", self.video_time_stamp)

        for track in tracked_objects:

            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            lower_center_xy = (int(((xmax - xmin)/2) + xmin), ymax) 
            lower_center = Point(lower_center_xy)
            identity = track.track_id

            person_info = self.data[gnrl.PERSON_OBJECTS][identity]

            if self.dt_region.contains(lower_center):
                #print("--- LC in DT region ---", identity)

                if identity not in self.track_id_stats:
                    self.track_id_stats[identity] = {
                        'track_id': identity,
                        'start_time': self.video_time_stamp,
                        'end_time': self.video_time_stamp,
                        'entry_status': 'region',
                    }
                
                else:
                    self.track_id_stats[identity]['end_time'] = self.video_time_stamp

            else:
                if identity in self.track_id_stats and self.track_id_stats[identity]['entry_status'] == 'region':
                    #print("Track id left region: ", identity)

                    dwell_time_diff = self.track_id_stats[identity]['end_time'] - self.track_id_stats[identity]['start_time']
                    dwell_time = dwell_time_diff.total_seconds()
                    #print("Dwell time for track id: ", dwell_time, identity)

                    if dwell_time > self.dwell_threshold:
                        dwells_to_send.append(round(dwell_time, 2))
                        person_info[gnrl.dt] = round(dwell_time, 2)
                        person_info[gnrl.sec] = self.sec_id
                        person_info[gnrl.SKILL] = 'dwelltime'
                        self.data[gnrl.DATA][identity] = person_info

                        del self.track_id_stats[identity]

                    # dwells_to_send.append(round(dwell_time, 2))
                    # person_info[gnrl.dt] = round(dwell_time, 2)
                    # person_info[gnrl.sec] = self.sec_id
                    # person_info[gnrl.SKILL] = 'dwelltime'
                    # self.data[gnrl.DATA][identity] = person_info

                    #del self.track_id_stats[identity]

    def apply(self):

        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]
        self.update_dwell_stats_zonal_single_region(tracked_objects)

        #self.visualizer.show_custom_dt_new(frame, self.shrunken_polygon, self.data)
        #self.visualizer.show_custom_dt_new_write_video(frame, self.shrunken_polygon, self.write_video, self.data)
        
        #self.visualizer.show_custom_dt(frame, self.data)
        #self.visualizer.draw_shrunken_polygon(frame, self.shrunken_polygon)
        return frame

       

