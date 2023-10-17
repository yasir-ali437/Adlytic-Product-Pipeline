import sys
sys.path.append("..")

from skill import Skill
from shapely.geometry import Point, Polygon
from statistics import mode 
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer
from memory import Memory
from pathlib import Path
import numpy as np
import cv2
from helper import Helper as hlp
import gc
import os
from datetime import timedelta
from objects import Objects as obj

class Entry_Exit_Module(Skill):

    def __init__(self, stream_id):
        self.stream_id = stream_id

        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)

        self.entry_exit_regions = self.data[gnrl.POLYGON].get('enx')
        self.p_en, self.p_ex, self.entry_height_threshold = self.extract_entry_exit_regions(self.entry_exit_regions)

        self.entry_exit_stats = {
            'entries': 0,
            'exits': 0,
            'male_count': 0,
            'female_count': 0
        }

        self.track_id_frame_leave_timer = {}
        self.ids_in_current_frame = []
        self.deleted_ids = []

        args = hlp.build_argparser()

        self.visualize = args.visualize
        self.write_output = args.write_output
        self.vid_writepath = args.vid_writepath
        self.video_format = args.video_format

        if self.visualize or self.write_output:
            self.visualizer = Visualizer(stream_id)

        # Age region used for registering bounding box heights
        self.age_region = self.data[gnrl.POLYGON].get('age')
        if self.age_region is not None:
            self.age_region, self.region_coords = self.extract_age_region(self.age_region)

        self.count_inside = self.data[gnrl.IS_INSIDE]


    def extract_entry_exit_regions(self, entry_exit_regions): # this function is tailor-made for a single entry-exit region pair, can be extended for multiple regions

        entry_exit_region = entry_exit_regions[0]
        entry_region = entry_exit_region.get('en') # entry region coordinates
        exit_region = entry_exit_region.get('ex') # exit region coordinates

        entry_height_threshold = entry_exit_region.get('en_th')

        x_en = []
        y_en = []

        x_ex = []
        y_ex = []

        for i in entry_region:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        for j in exit_region:
            x_ex.append(list(j.values())[0])
            y_ex.append(list(j.values())[1])

        p_en = Polygon(list(zip(x_en, y_en))) # entry region polygon

        p_ex = Polygon(list(zip(x_ex, y_ex))) # exit region polygon

        return p_en, p_ex, entry_height_threshold

    def extract_age_region(self, age_height_region):

        age_region = age_height_region

        x_en = []
        y_en = []

        for i in age_region:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        coords = []
        # Append region coordinates
        for (x, y) in zip(x_en, y_en):
            co = (int(x), int(y))
            coords.append(co)

        #coords = [(x_en[0],y_en[0]), (x_en[1], y_en[1]), (x_en[2], y_en[2]), (x_en[3], y_en[3]), (x_en[4], y_en[4]), (x_en[0],y_en[0])]

        p_age = Polygon(list(zip(x_en, y_en))) # age region polygon

        return p_age, coords

    def update_entry_exit_stats(self, frame, tracked_objects, momentum_term = 0.3):

        if self.data[gnrl.FRAME_COUNT] == 1:
            self.video_time_stamp = self.data[gnrl.VIDEO_TIMESTAMP]

        self.video_time_stamp += timedelta(seconds=(1/(self.data[gnrl.VIDEO_FPS])))

        cid = self.data[gnrl.CID]

        for track in tracked_objects:
            
            identity = track.track_id
            class_id = track.class_id
            
            if identity not in self.entry_exit_stats:
                self.entry_exit_stats[identity] = {
                    
                    "centroids": [],
                    "found_on_entry": False,
                    "found_on_exit": False,
                    "has_entered": False,
                    "has_exited": False,
                    "sending_status": False,
                    "region": "",
                    "gender": [],
                    "age" : [],
                    "is_inside": False,
                    "height": []
                }

            if identity not in self.track_id_frame_leave_timer:
                self.track_id_frame_leave_timer[identity] = 0  
                
            x, y, w, h = track.tlwh
       
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            #body_crop = frame[ymin:ymax, xmin: xmax]

            lower_center = (((xmax - xmin)/2) + xmin, ymax)
            lower_center = Point(lower_center)

            #person_info = self.data[gnrl.PERSON_OBJECTS][identity]
            person_info = obj.create_person_object(cid, id=identity, T=self.video_time_stamp, MK=-1, EMP=0)

            if len(self.entry_exit_stats[identity]["centroids"]) >= 1:

                # Centroid update
                prev = self.entry_exit_stats[identity]["centroids"].pop(-1)

                # Add momentum to the centroids
                cx = ((xmax - xmin) / 2) + xmin
                cy = ymax

                px = prev[0]
                py = prev[1]

                cx = (momentum_term * px) + ((1 - momentum_term) * cx)
                cy = (momentum_term * py) + ((1 - momentum_term) * cy)

                centroid = (cx, cy)
                self.entry_exit_stats[identity]["centroids"].append(centroid)
                lower_center = Point(cx,cy)

                # Check if the lower center is in exit region
                if self.p_ex.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_exit"] and not self.entry_exit_stats[identity]["found_on_entry"]:
                    self.entry_exit_stats[identity]["found_on_exit"] = True
                    self.entry_exit_stats[identity]["sending_status"] = False

                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                    if h > 0:
                        self.entry_exit_stats[identity]['height'].append(h)

                elif self.p_en.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_entry"] and not self.entry_exit_stats[identity]["found_on_exit"]:
                    self.entry_exit_stats[identity]["found_on_entry"] = True
                    self.entry_exit_stats[identity]["sending_status"] = False

                    if self.count_inside:
                        self.entry_exit_stats[identity]["is_inside"] = True

                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                    # Commented out since age already calculated when person enters entry region #
                    # if Path('./threshold_files/age_height_thresholds.npy').is_file():
                    #     data = np.load('./threshold_files/age_height_thresholds.npy')
                    #     thresh_entry = np.mean(data)

                    #     if h >= thresh_entry:
                    #         self.entry_exit_stats[identity]["age"].append(1)

                    #     else:
                    #         self.entry_exit_stats[identity]["age"].append(0)

                # elif self.p_en.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_entry"] and\
                #     self.entry_exit_stats[identity]["found_on_exit"] and not self.entry_exit_stats[identity]["has_entered"] and\
                #          not self.entry_exit_stats[identity]["is_inside"]:

                elif self.p_en.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_entry"] and\
                    self.entry_exit_stats[identity]["found_on_exit"] and not self.entry_exit_stats[identity]["has_entered"]:

                    # Don't count person if is_inside is already True
                    if self.entry_exit_stats[identity]["is_inside"]:
                        continue

                    self.entry_exit_stats[identity]["found_on_entry"] = True
                    self.entry_exit_stats[identity]["found_on_exit"] = False
                    self.entry_exit_stats[identity]["has_entered"] = True
                    self.entry_exit_stats[identity]["sending_status"] = True
                    self.entry_exit_stats["entries"] += 1
                    
                    if self.count_inside:
                        self.entry_exit_stats[identity]["is_inside"] = True

                    self.data[gnrl.POLYGON_ENTRIES] += 1    

                    person_info[gnrl.EN] = 1

                    person_info[gnrl.SKILL] = 'footfall'

                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                            
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                    if len(self.entry_exit_stats[identity]['gender']) > 0:
                        try:
                            maximum = mode(self.entry_exit_stats[identity]['gender'])
                        except:
                            maximum = 1

                        if maximum == 0:
                            self.entry_exit_stats['female_count'] += 1
                            self.data[gnrl.FEMALE_COUNT] += 1
                            person_info[gnrl.GD] = 0 
                        else:
                            self.entry_exit_stats['male_count'] += 1
                            self.data[gnrl.MALE_COUNT] += 1
                            person_info[gnrl.GD] = 1 

                    #Calculate and write average height values to threshold file
                    if len(self.entry_exit_stats[identity]["height"]) > 0:
                        N = 5
                        last_n_values = self.entry_exit_stats[identity]["height"][-N:]
                        avg_height = sum(last_n_values) / len(last_n_values)
                        avg_height = round(avg_height, 2)
                        
                        # Commented out on 22-04-23 due to exception in line 261
                        #if Path(hlp.read_age_threshold_path('avg_age_height_values')).is_file():
                        #    old_data = np.load(hlp.read_age_threshold_path('avg_age_height_values'))
                        #    new_data = np.append(old_data, avg_height)
                        #    np.save(hlp.read_age_threshold_path('avg_age_height_values'), np.array([new_data]))
                        #else:
                        #    np.save(hlp.read_age_threshold_path('avg_age_height_values'), np.array([avg_height]))

                        if avg_height >= self.entry_height_threshold:
                            self.entry_exit_stats[identity]["age"].append(1)

                        else:
                            self.entry_exit_stats[identity]["age"].append(0)

                    if len(self.entry_exit_stats[identity]['age']) > 0:
                        try:
                            maximum = mode(self.entry_exit_stats[identity]['age'])
                        except:
                            maximum = 1

                        if maximum == 0:
                            self.data[gnrl.KID_COUNT] += 1
                            person_info[gnrl.A] = 0 
                        else:
                            self.data[gnrl.ADULT_COUNT] += 1
                            person_info[gnrl.A] = 1

                    #self.data[gnrl.DATA][identity] = person_info
                    self.data[gnrl.DATA].append(person_info)

                elif self.p_ex.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_exit"] and self.entry_exit_stats[identity]["found_on_entry"] and not self.entry_exit_stats[identity]["has_exited"]:
                    self.entry_exit_stats[identity]["found_on_exit"] = True
                    self.entry_exit_stats[identity]["found_on_entry"] = False
                    self.entry_exit_stats[identity]["has_exited"] = True
                    self.entry_exit_stats[identity]["sending_status"] = True
                    self.entry_exit_stats["exits"] += 1
                    self.data[gnrl.POLYGON_EXITS] += 1

                    person_info[gnrl.EN] = 0

                    person_info[gnrl.SKILL] = 'footfall'

                    '''
                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                    if len(self.entry_exit_stats[identity]['gender']) > 0:
                        try:
                            maximum = mode(self.entry_exit_stats[identity]['gender'])
                        except:
                            maximum = 1

                        if maximum == 0:
                            self.entry_exit_stats['female_count'] += 1
                            self.data[gnrl.FEMALE_COUNT] += 1 
                        else:
                            self.entry_exit_stats['male_count'] += 1
                            self.data[gnrl.MALE_COUNT] += 1 
                    '''

                    #self.data[gnrl.DATA][identity] = person_info
                    self.data[gnrl.DATA].append(person_info)

                elif self.p_ex.contains(lower_center):
                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                        if h > 0:
                            self.entry_exit_stats[identity]["height"].append(h)

                    self.entry_exit_stats[identity]["sending_status"] = False
                    
                elif self.p_en.contains(lower_center):
                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                        if h > 0:
                            self.entry_exit_stats[identity]["height"].append(h)

                    self.entry_exit_stats[identity]["sending_status"] = False

                # Check if lower center lies inside height region
                if self.age_region is not None:
                    if self.age_region.contains(lower_center):
                        # Height
                        if h > 0:
                            self.entry_exit_stats[identity]["height"].append(h)

                        # Gender
                        if class_id != None:
                            if class_id == 0:
                                self.entry_exit_stats[identity]['gender'].append(1)
                                
                            elif class_id == 1:
                                self.entry_exit_stats[identity]['gender'].append(0)

            else:
                lower_center = (((xmax - xmin)/2) + xmin, ymax)
                self.entry_exit_stats[identity]["centroids"].append(lower_center)

        wait_timer_frames = int(self.data[gnrl.VIDEO_FPS] * 10)

        self.deleted_ids = []
        for k,v in self.track_id_frame_leave_timer.items():
            if k not in self.ids_in_current_frame:
                self.track_id_frame_leave_timer[k]+=1
            else:
                self.track_id_frame_leave_timer[k]=0
            if self.track_id_frame_leave_timer[k]>=wait_timer_frames:

                self.entry_exit_stats.pop(k, False)
                self.deleted_ids.append(k)
                gc.collect()

        for ids in self.deleted_ids:
            self.track_id_frame_leave_timer.pop(ids, False)


    def apply(self):
        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]

        self.ids_in_current_frame = []
        for track in tracked_objects:
            self.ids_in_current_frame.append(track.track_id)

        self.update_entry_exit_stats(frame, tracked_objects)

        if self.visualize:    
            self.visualizer.show_custom_enx(frame, self.data)

        if self.write_output:
            if self.data[gnrl.FRAME_COUNT] == 1:
                if not os.path.isdir(os.path.abspath(self.vid_writepath.split('/')[1])):
                    os.mkdir(os.path.abspath(self.vid_writepath.split('/')[1]))

                fps = self.data[gnrl.VIDEO_FPS]
                video_width = self.data[gnrl.VIDEO_WIDTH]
                video_height = self.data[gnrl.VIDEO_HEIGHT]
                size = (video_width, video_height)
                fourcc = cv2.VideoWriter_fourcc(*'MPEG')
                self.write_video = cv2.VideoWriter(self.vid_writepath, fourcc, fps, size)

            self.visualizer.show_custom_enx_write_video(frame, self.write_video, self.data)
        
        return frame