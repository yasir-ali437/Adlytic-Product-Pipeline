import sys

sys.path.append("..")
#import os
#import pickle
from skill import Skill
from shapely.geometry import Point, Polygon
#from helper import Helper as hlp
from statistics import mode 
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer
#import time
#import datetime
from memory import Memory
#from objects import Objects as obj

class Entry_Exit_Module(Skill):

    def __init__(self, stream_id):
        self.stream_id = stream_id
        #config_path = './config'
        #self.config_path = os.path.join(config_path, str(self.stream_id) + "_entry_exit_module_config.pickle")

        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)

        self.entry_exit_regions = self.data[gnrl.POLYGON].get('enx')
        self.p_en, self.p_ex = self.extract_entry_exit_regions(self.entry_exit_regions)

        self.entry_exit_stats = {
            'entries': 0,
            'exits': 0,
            'male_count': 0,
            'female_count': 0
        }
        self.visualizer = Visualizer(stream_id)

    def extract_entry_exit_regions(self, entry_exit_regions): # this function is tailor-made for a single entry-exit region pair, can be extended for multiple regions

        entry_exit_region = entry_exit_regions[0]
        entry_region = entry_exit_region.get('en') # entry region coordinates
        exit_region = entry_exit_region.get('ex') # exit region coordinates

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

        return p_en, p_ex

    def update_entry_exit_stats(self, frame, tracked_objects, momentum_term = 0.3):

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
                    "gender" : []
                }
            x, y, w, h = track.tlwh
       
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            body_crop = frame[ymin:ymax, xmin: xmax]

            lower_center = (((xmax - xmin)/2) + xmin, ymax)
            lower_center = Point(lower_center)
            person_info = self.data[gnrl.PERSON_OBJECTS][identity]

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

                # check if the center is in inside that mask ROI
                if self.p_ex.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_exit"] and not self.entry_exit_stats[identity]["found_on_entry"]:
                    
                    self.entry_exit_stats[identity]["found_on_exit"] = True
                    self.entry_exit_stats[identity]["sending_status"] = False

                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)
                    
                elif self.p_en.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_entry"] and not self.entry_exit_stats[identity]["found_on_exit"]:
                    
                    self.entry_exit_stats[identity]["found_on_entry"] = True
                    self.entry_exit_stats[identity]["sending_status"] = False

                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)
                    
                elif self.p_en.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_entry"] and self.entry_exit_stats[identity]["found_on_exit"]:

                    self.entry_exit_stats[identity]["found_on_entry"] = True
                    self.entry_exit_stats[identity]["found_on_exit"] = False
                    self.entry_exit_stats[identity]["has_entered"] = True
                    self.entry_exit_stats[identity]["has_exited"] = False
                    self.entry_exit_stats[identity]["sending_status"] = True
                    self.entry_exit_stats["entries"] += 1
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
    
                    self.data[gnrl.DATA][identity] = person_info

                elif self.p_ex.contains(lower_center) and not self.entry_exit_stats[identity]["found_on_exit"] and self.entry_exit_stats[identity]["found_on_entry"]:

                    self.entry_exit_stats[identity]["found_on_exit"] = True
                    self.entry_exit_stats[identity]["found_on_entry"] = False
                    self.entry_exit_stats[identity]["has_exited"] = True
                    self.entry_exit_stats[identity]["has_entered"] = False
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

                    self.data[gnrl.DATA][identity] = person_info

                elif self.p_ex.contains(lower_center):

                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                    self.entry_exit_stats[identity]["sending_status"] = False
                    
                elif self.p_en.contains(lower_center):

                    if class_id != None:
                        if class_id == 0:
                            self.entry_exit_stats[identity]['gender'].append(1)
                        elif class_id == 1:
                            self.entry_exit_stats[identity]['gender'].append(0)

                    self.entry_exit_stats[identity]["sending_status"] = False

            else:
                lower_center = (((xmax - xmin)/2) + xmin, ymax)
                self.entry_exit_stats[identity]["centroids"].append(lower_center)

    def apply(self):
        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]
        # detections = self.data[gnrl.DETECTIONS]
        self.update_entry_exit_stats(frame, tracked_objects)
        # self.visualizer.show(frame, self.data, draw_polygon=True)

        self.visualizer.show_custom_enx(frame, self.data)
        
        # self.visualizer.show_tracker(frame, tracked_objects)
        # self.visualizer.show_detector(frame, detections)
        return frame