import cv2
import numpy as np

from shapely.geometry import Point, Polygon
from skill import Skill
from memory import Memory
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer

from datetime import timedelta
from collections import defaultdict


class Zonal_Footfall_Dwell_Module(Skill):

    def __init__(self, stream_id):

        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)
        self.dt_region_object = self.data[gnrl.POLYGON].get('dt')
        self.sec_id, self.dt_region, self.region_coords = self.extract_dwell_regions(self.dt_region_object)

        #self.last_count = 0
        self.dwell_region_times_list = []
        self.visualizer = Visualizer(stream_id)
        self.shrunken_polygon = None

        self.track_id_lc_dict = {} # track id: last lower center
        self.track_id_time_dict = {} # track id: entry time

        self.already_registered_track_id = []

        self.bbox_radius_threshold = 5 # Modify according to needs

        #self.frame_count = 0

        #print(self.data[gnrl.STREAM_PROCESSING_DICT])
        # key = list(self.data[gnrl.STREAM_PROCESSING_DICT][0].keys())
        # self.video_time_stamp = key[0]
        
        #print("Video timestamp in DWELL TIME: ", self.video_time_stamp)

        #print(self.data[gnrl.STREAM_PROCESSING_DICT])
        #print(self.data[gnrl.STREAM_PROCESSING_DICT][0])
        # cap = self.data[gnrl.STREAM_PROCESSING_DICT][0].get(self.video_time_stamp)['cap']
        # #print("Cap: ", cap)

        # self.video_fps = cap.get(cv2.CAP_PROP_FPS)
        #print("Video FPS: ", self.video_fps)

        # video_width = 512
        # video_height = 512
        video_width = 1920
        video_height = 1080
        fps = 25
        size = (video_width, video_height)
        fourcc = cv2.VideoWriter_fourcc(*'MPEG')
   
        #self.write_video = cv2.VideoWriter('hp-kids-shoes-dwell-radius-5-conf-0-45.avi', fourcc, fps, size)
        #self.write_video = cv2.VideoWriter('hp-tid-switch-test-0-25-conf-thres.avi', fourcc, fps, size)
        self.write_video = cv2.VideoWriter('test-vid.avi', fourcc, fps, size)

        self.current_tracks = []
        self.previous_tracks = []
        #self.lost_track_id_counter = Counter({})
        self.lost_track_id_counter = {}
        self.track_id_exit_time = {}

        self.track_id_stats = {}

        self.tids_to_post = []

        # Hardcoded dwelltime threshold
        self.dwell_threshold = 2 # Ignore tracks whose dwell time is less than 2 secs

        # Dwell threshold from API
        #self.dwell_threshold = self.dt_region[0].get('dwellThreshold')

    def extract_dwell_regions(self, dt_regions): 
        dt_region = dt_regions[0]

        cam = dt_region.get('cam')
        sec_id = dt_region.get('sec_id')
        #print("Sec id: ", sec_id)

        x_en = []
        y_en = []

        for i in cam:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        #print("################### ", x_en, y_en)

        coords = []
        # Append region coordinates
        for (x, y) in zip(x_en, y_en):
            co = (int(x), int(y))
            coords.append(co)

        #coords = [(x_en[0],y_en[0]), (x_en[1], y_en[1]), (x_en[2], y_en[2]), (x_en[3], y_en[3]), (x_en[4], y_en[4]), (x_en[0],y_en[0])]

        p_en = Polygon(list(zip(x_en, y_en)))
        return sec_id, p_en, coords

    def update_dwell_stats_zonal_single_region(self, tracked_objects):
        #print("Update dwell stats called")
        #region_count = 0
        #last_count = 0
        #dwells_to_send = []

        #print("Self sec id: ", self.sec_id)
        #print("DT Region: ", self.dt_region)
        #print("Region coords: ", self.region_coords)

        #coords = [(1127, 464), (742, 467), (717, 764), (1209, 761), (1127, 464)]
        ### Shrunken polygon code
        # Reduce dwell region by factor of 10%
        factor = 0.1 #original
        #factor = 0.05

        xs = [i[0] for i in self.region_coords]
        ys = [i[1] for i in self.region_coords]
        x_center = 0.5 * min(xs) + 0.5 * max(xs)
        y_center = 0.5 * min(ys) + 0.5 * max(ys)

        min_corner = Point(min(xs), min(ys))
        max_corner = Point(max(xs), max(ys))
        center = Point(x_center, y_center)
        shrink_distance = center.distance(min_corner)*factor

        #assert abs(shrink_distance - center.distance(max_corner)) < 0.0001

        my_polygon = Polygon(self.region_coords)
        my_polygon_shrunken = my_polygon.buffer(-shrink_distance)

        #print("Shrunken region: ", my_polygon_shrunken)

        self.shrunken_polygon = my_polygon_shrunken

        #print("------ Frame count in DWELL: ", self.data[gnrl.FRAME_COUNT])

        if self.data[gnrl.FRAME_COUNT] == 1:
            self.video_time_stamp = self.data[gnrl.VIDEO_TIMESTAMP]

        self.video_time_stamp += timedelta(seconds=(1/(self.data[gnrl.VIDEO_FPS])))

        # self.frame_count += 1
        # #print("Frame count: ", self.frame_count)

        # if self.frame_count == 1:
        #     self.video_time_stamp = self.video_time_stamp

        # self.video_time_stamp += timedelta(seconds=(1/(self.video_fps)))

        #print("FINAL VIDEO TIMESTAMP: ", self.video_time_stamp)

        self.current_tracks = []
        self.ct_lc = {}
        #similarity_dict = {}
        person_info = None

        wait_timer_frames = 0
        video_fps = self.data[gnrl.VIDEO_FPS]

        # Wait for 5 secs after person leaves dwell region and then write record
        wait_timer_frames = int(video_fps * 5)
        #print("Wait timer frames: ", wait_timer_frames)

        # Add all track ids in frame in dt region to current tracks
        for track in tracked_objects:
            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            lower_center_xy = (int(((xmax - xmin)/2) + xmin), ymax) 
            lower_center = Point(lower_center_xy)
            track_id = track.track_id

            # Use half bbox width as lower center radius threshold
            bbox_width = xmax - xmin
            #bbox_width = int(bbox_width / 2)
            bbox_width = int(bbox_width / self.bbox_radius_threshold)

            #person_info = self.data[gnrl.PERSON_OBJECTS][track_id]

            if self.dt_region.contains(lower_center):
                self.ct_lc.update({track_id: [lower_center_xy, bbox_width]})
                self.current_tracks.append(track_id)
                
        #print(self.ct_lc)

        print("-------------------")
        print("Current: ", list(self.ct_lc.keys()))
        print("Previous: ", self.previous_tracks)
        print("-----------------")

        lost_ids_current = set(list(self.ct_lc.keys())).difference(set(self.previous_tracks))
        lost_ids_current = sorted(list(lost_ids_current))
        print("CURRENT DIFF: ", lost_ids_current)

        # Track ids present in previous and not in current
        lost_ids_previous = set(self.previous_tracks).difference(set(list(self.ct_lc.keys())))
        lost_ids_previous = sorted(list(lost_ids_previous))
        print("PREVIOUS DIFF: ", lost_ids_previous)

        # Add current id to dict if not present otherwise update its values
        if len(lost_ids_previous) == 0 and len(lost_ids_current) > 0:
            for current_track_id in lost_ids_current:
                lc_w = self.ct_lc.get(current_track_id)

                center_x = lc_w[0][0]
                center_y = lc_w[0][1]
                lower_center_current = lc_w[0]
                lower_center = Point(lower_center_current)

                bbox_width = lc_w[1]

                # Use half bbox width as lower center radius threshold
                bbox_width = xmax - xmin
                #bbox_width = int(bbox_width / 2)
                bbox_width = int(bbox_width / self.bbox_radius_threshold)
                #print("Bbox width: ", bbox_width)

                # Square around bottom center (threshold of bbox_width pixels)
                top_left = (center_x - bbox_width, center_y + bbox_width)
                bottom_left = (center_x - bbox_width, center_y - bbox_width)
                top_right = (center_x + bbox_width, center_y + bbox_width)
                bottom_right = (center_x + bbox_width, center_y - bbox_width)

                if self.dt_region.contains(lower_center) and not self.shrunken_polygon.contains(lower_center):
                    entry_status = "bordered"
                    safe_entry = False

                    if self.data[gnrl.FRAME_COUNT] > 1 and current_track_id in self.track_id_stats:
                        if self.track_id_stats[current_track_id]['entry_status'] == 'shrunken':
                            print("Track id moved from shrunken to bordered: ", current_track_id)
                            print("#### Setting safe exit as True ####")
                            self.track_id_stats[current_track_id]['entry_status'] = 'bordered'
                            self.track_id_stats[current_track_id]['safe_exit'] = True

                elif self.shrunken_polygon.contains(lower_center):
                    entry_status = "shrunken"

                    # If person already in shrunken region at the start of video
                    if self.data[gnrl.FRAME_COUNT] == 1:
                        safe_entry = True
                    else:
                        safe_entry = False
                else:
                    entry_status = "frame"
                    if current_track_id not in self.track_id_stats:
                        safe_entry = False

                if current_track_id not in self.track_id_stats:
                    #person_info = self.data[gnrl.PERSON_OBJECTS][current_track_id]

                    self.track_id_stats[current_track_id] = {
                        'track_id': current_track_id,
                        'start_time': self.video_time_stamp,
                        'end_time': self.video_time_stamp,
                        'lower_center': lower_center_current,
                        'wait_timer': 0,
                        'radius': (top_left, bottom_left, top_right, bottom_right),
                        'entry_status': entry_status,
                        'safe_entry': safe_entry,
                        'safe_exit': False,
                        'frame_number': self.data[gnrl.FRAME_COUNT]
                    }
        
                else:
                    self.track_id_stats[current_track_id]['end_time'] = self.video_time_stamp
                    self.track_id_stats[current_track_id]['lower_center'] = lower_center_xy
                    self.track_id_stats[current_track_id]['radius'] = (top_left, bottom_left, top_right, bottom_right)
                    
                    self.track_id_stats[current_track_id]['entry_status'] = entry_status

                    # Frame number on which current track id was encountered
                    self.track_id_stats[current_track_id]['frame_number'] = self.data[gnrl.FRAME_COUNT]

        # Increment wait timer for track ids present in previous and not in current 
        elif len(lost_ids_previous) > 0 and len(lost_ids_current) == 0:
            for track_id in lost_ids_previous:
                if track_id in self.track_id_stats:
                    print("INCREMENT WAIT TIMER FOR TRACK ID: ", track_id)
                    self.track_id_stats[track_id]['wait_timer'] += 1

                    lower_center_current = self.track_id_stats[track_id]['lower_center']
                    lower_center = Point(lower_center_current)

                    if self.dt_region.contains(lower_center) and not self.shrunken_polygon.contains(lower_center):
                        entry_status = "bordered"
                        safe_entry = False

                        if self.data[gnrl.FRAME_COUNT] > 1:
                            if self.track_id_stats[track_id]['entry_status'] == 'shrunken':
                                print("Track id moved from shrunken to bordered: ", track_id)
                                print("#### Setting safe exit as True ####")
                                self.track_id_stats[track_id]['entry_status'] = 'bordered'
                                self.track_id_stats[track_id]['safe_exit'] = True

                    elif self.shrunken_polygon.contains(lower_center):
                        entry_status = "shrunken"

                        # If person already in shrunken region at the start of video
                        if self.data[gnrl.FRAME_COUNT] == 1:
                            safe_entry = True
                        else:
                            safe_entry = False
                    else:
                        entry_status = "frame"            

        # If both previous and current difference is there, then check for switched ids
        elif len(lost_ids_previous) > 0 and len(lost_ids_current) > 0:
            #print("PREVIOUS AND CURRENT > 0")
            tid_replace_list = []
            for current_track_id in lost_ids_current:
                #print("Current track id: ", current_track_id)

                #bbox = tlbr_points.get(current_track_id)
                lc_w = self.ct_lc.get(current_track_id)

                #center_x = lc_w[0][0]
                #center_y = lc_w[0][1]
                lower_center_current = lc_w[0]
                #print("BBOX: ", bbox)

                #xmin, ymin, xmax, ymax = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
                #lower_center_current = (int(((xmax - xmin)/2) + xmin), ymax)

                #print("Lower center: ", lower_center_current)

                #similarity_dict = {}
                similarity_dict_current = {}

                for previous_track_id in lost_ids_previous:
                    #print("Previous track id: ", previous_track_id)

                    lc_previous = self.track_id_stats[previous_track_id].get('lower_center')
                    #print("LC previous: ", lc_previous)

                    lc_np_c = np.array(lower_center_current)
                    lc_np_p = np.array(lc_previous)

                    # Calculate euclidean distance between the pair
                    sum_sq = np.sum(np.square(lc_np_c - lc_np_p))
                    eucl_dist = np.sqrt(sum_sq)
                    #similarity_dict.update({previous_track_id: int(eucl_dist)}) # update key with its distance from the current key
                    #similarity_dict_current.update({current_track_id: int(eucl_dist)})
                    similarity_dict_current.update({current_track_id: {previous_track_id: int(eucl_dist)}})

            # minval = min(similarity_dict.values())
            # track_id_to_replace = [k for k, v in similarity_dict.items() if v==minval][0]
            # track_id_to_replace_with = [k for k, v in similarity_dict_current.items() if v==minval][0]

            previous_current_tid_distance = {}
            for key, val in similarity_dict_current.items():
                min_val = float('inf')
                min_key = 0
                for k, v in val.items():
                    # print(v)
                    # print(min_val)
                    if v < min_val:
                        min_val = v
                        min_key = k

                #print(min_key)
                # res[key] = {min_key: min_val}
                previous_current_tid_distance[(min_key, key)] = min_val  # {(1, 3): 10, (2, 4): 10, (2, 5): 8}

            #print(res) #{3: {1:10}, 4: {2:10}, 5: {2:8}}
            #print(previous_current_tid_distance)

            #my_dict_ = {(1, 3): 10, (2, 4): 10, (2, 5): 8}
            d = defaultdict(int)
            closest_previous_to_current_tid = {}
            for k, v in previous_current_tid_distance.items():
                d[k[0]]+=1
            for k, v in previous_current_tid_distance.items():
                if d[k[0]] == 1:
                    closest_previous_to_current_tid.update({k[0]:{k[1]: v}})
                    # replace prev trackid with new trackid
                else:
                    if k[0] not in closest_previous_to_current_tid:
                        closest_previous_to_current_tid.update({k[0]:{k[1]: v}})
                    else:
                        if v < list(closest_previous_to_current_tid[k[0]].values())[0]:
                            closest_previous_to_current_tid.update({k[0]:{k[1]: v}}) # this new dictionary will contain all closest trackids, 1:{3:10}. 2:{5:8}

            #print(closest_previous_to_current_tid)

            for k, v in closest_previous_to_current_tid.items():
                
                track_id_to_replace = k
                track_id_to_replace_with = list(v.keys())[0]

                tid_replace_list.append(track_id_to_replace_with)

                region_coords = self.track_id_stats[track_id_to_replace].get('radius')
                # Extract border coords of square region
                tl = region_coords[0]
                bl = region_coords[1]
                tr = region_coords[2]
                br = region_coords[3]

                # Check if lower center lies inside the square region, regard the track_id as the same person
                if lower_center_current[0] > tl[0] and lower_center_current[1] < tl[1] and lower_center_current[0] > bl[0] and lower_center_current[1] > bl[1] and \
                    lower_center_current[0] < tr[0] and lower_center_current[1] < tr[1] and lower_center_current[0] < br[0] and lower_center_current[1] > br[1]:

                    print("Current track id falls IN radius: ", current_track_id)
                    self.track_id_stats[current_track_id] = self.track_id_stats[track_id_to_replace]
                    self.track_id_stats[current_track_id]['track_id'] = current_track_id
                    del self.track_id_stats[track_id_to_replace]

                # if the lower center lies outside the square region, register the track_id as a new person
                else:
                    print("Current track id falls OUTSIDE radius: ", current_track_id)

                    if self.dt_region.contains(lower_center) and not self.shrunken_polygon.contains(lower_center):
                        entry_status = "bordered"
                        safe_entry = False

                    elif self.shrunken_polygon.contains(lower_center):
                        entry_status = "shrunken"

                        # If person already in shrunken region at the start of video
                        if self.data[gnrl.FRAME_COUNT] == 1:
                            safe_entry = True
                        else:
                            safe_entry = False
                    else:
                        entry_status = "frame"

                    if current_track_id not in self.track_id_stats:
                        bbox_width = lc_w[1]

                        center_x = lower_center_current[0]
                        center_y = lower_center_current[1]

                        #print("Bbox width: ", bbox_width)

                        # Square around bottom center (threshold of bbox_width pixels)
                        top_left = (center_x - bbox_width, center_y + bbox_width)
                        bottom_left = (center_x - bbox_width, center_y - bbox_width)
                        top_right = (center_x + bbox_width, center_y + bbox_width)
                        bottom_right = (center_x + bbox_width, center_y - bbox_width)

                        self.track_id_stats[current_track_id] = {
                            'track_id': current_track_id,
                            'start_time':  self.video_time_stamp,
                            'end_time': self.video_time_stamp,
                            'wait_timer': 0,
                            "lower_center": lower_center_current,
                            "radius": (top_left, bottom_left, top_right, bottom_right),
                            'entry_status': entry_status,
                            'safe_entry': safe_entry,
                            'safe_exit': False,
                            'frame_number': self.data[gnrl.FRAME_COUNT]
                        }

                    else:
                        self.track_id_stats[current_track_id]['end_time'] = self.video_time_stamp
                        self.track_id_stats[current_track_id]['lower_center'] = lower_center_xy
                        #self.track_id_stats[current_track_id]['radius'] = (top_left, bottom_left, top_right, bottom_right)
                        
                        self.track_id_stats[current_track_id]['entry_status'] = entry_status

                        self.track_id_stats[current_track_id]['frame_number'] = self.data[gnrl.FRAME_COUNT]

                    # Update wait timer for all ids in previous tracks
                    for previous_track_id in lost_ids_previous:
                        print("Previous track id: ", previous_track_id)

                        if previous_track_id in self.track_id_stats:
                            self.track_id_stats[previous_track_id]['wait_timer'] += 1

        # Both previous and current diff empty
        else:
            # Increment wait timer for all track ids in employee stats not present in current tracks
            person_stats_tids = list(self.track_id_stats.keys())
            for tid in person_stats_tids:
                #print("CT_LC: ", self.ct_lc)
                if tid not in self.ct_lc:
                    #print("Incrementing wait timer for track id: ", tid)
                    self.track_id_stats[tid]['wait_timer'] += 1

            # Update values for all current track ids present in track_id_stats dict
            for current_track_id, lc_w in self.ct_lc.items():
                print(lc_w)

                center_x = lc_w[0][0]
                center_y = lc_w[0][1]

                bbox_width = lc_w[1]

                # Square around bottom center (threshold of bbox_width pixels)
                top_left = (center_x - bbox_width, center_y + bbox_width)
                bottom_left = (center_x - bbox_width, center_y - bbox_width)
                top_right = (center_x + bbox_width, center_y + bbox_width)
                bottom_right = (center_x + bbox_width, center_y - bbox_width)

                if current_track_id in self.track_id_stats:
                    self.track_id_stats[current_track_id]['end_time'] = self.video_time_stamp
                    self.track_id_stats[current_track_id]['lower_center'] = lower_center_xy
                    self.track_id_stats[current_track_id]['radius'] = (top_left, bottom_left, top_right, bottom_right)

        if self.data[gnrl.FRAME_COUNT] == self.data[gnrl.VIDEO_FRAMES]:
             print(self.track_id_stats)

        # Assign current tracks to previous tracks after all processing is finished
        self.previous_tracks = list(self.ct_lc.keys())
        tids_to_delete = []

        for track_id, tid_dict in self.track_id_stats.items():
            if tid_dict.get('safe_entry') and tid_dict.get('wait_timer') >= wait_timer_frames:
                print("Dwell TID: ", track_id)

                #person_info = self.data[gnrl.PERSON_OBJECTS][track_id]
                #print("Getting person info: ", person_info)

                #print("Track id left region: ", track_id)

                frame_to_fetch = self.track_id_stats[track_id]['frame_number']

                try:
                    person_info_ = self.data[gnrl.GLOBAL_PERSON_OBJECTS].get(frame_to_fetch)
                    person_info = person_info_.get(track_id)
                except Exception as e:
                    print("Exception while getting global object: ", e)
                    person_info_ = self.data[gnrl.GLOBAL_PERSON_OBJECTS].get(frame_to_fetch)
                    person_info = person_info_.get(track_id)

                dwell_time_diff = tid_dict.get('end_time') - tid_dict.get('start_time')
                dwell_time = dwell_time_diff.total_seconds()
                print("Dwell time for track id: ", dwell_time)

                #tids_to_delete.append(track_id)

                #self.tids_to_post.append((track_id, dwell_time))

                if dwell_time >= self.dwell_threshold:
                    #dwells_to_send.append(round(dwell_time, 2))
                    person_info[gnrl.dt] = round(dwell_time, 2)
                    person_info[gnrl.sec] = self.sec_id
                    person_info[gnrl.SKILL] = 'dwelltime'

                    print("Person info ID: ", person_info[gnrl.ID])

                    self.data[gnrl.DATA][track_id] = person_info

                    tids_to_delete.append(track_id)
                    self.tids_to_post.append((track_id, dwell_time))

                    # Remove track from dict after writing its data
                    #del self.track_id_stats[track_id]

        if len(tids_to_delete) > 0:
            for tid in tids_to_delete:
                del self.track_id_stats[tid]

        if self.data[gnrl.FRAME_COUNT] == self.data[gnrl.VIDEO_FRAMES]:
            print("-------------------------------")
            print("After deleting")
            print(self.tids_to_post)
            #print(self.track_id_stats)

        # Calculate dwell time for tracks that have left the region
        # for track in tracked_objects:
        #     x, y, w, h = track.tlwh
        #     xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
        #     lower_center_xy = (int(((xmax - xmin)/2) + xmin), ymax) 
        #     lower_center = Point(lower_center_xy)
        #     track_id = track.track_id

        #     if self.dt_region.contains(lower_center):
        #         pass

        #     else:
        #         #if track_id in self.track_id_stats and self.track_id_stats[track_id]['safe_entry'] and self.track_id_stats[track_id]['safe_exit']:
        #         if track_id in self.track_id_stats and self.track_id_stats[track_id]['safe_entry'] and \
        #             self.track_id_stats[track_id]['wait_timer'] >= wait_timer_frames:

        #             person_info = self.data[gnrl.PERSON_OBJECTS][track_id]
        #             print("Getting person info: ", person_info)

        #             #print("Track id left region: ", track_id)

        #             dwell_time_diff = self.track_id_stats[track_id]['end_time'] - self.track_id_stats[track_id]['start_time']
        #             dwell_time = dwell_time_diff.total_seconds()
        #             print("Dwell time for track id: ", dwell_time, track_id)

        #             if dwell_time >= 2:
        #                 dwells_to_send.append(round(dwell_time, 2))
        #                 person_info[gnrl.dt] = round(dwell_time, 2)
        #                 person_info[gnrl.sec] = self.sec_id
        #                 person_info[gnrl.SKILL] = 'dwelltime'

        #                 print("Person info ID: ", person_info[gnrl.ID])

        #                 self.data[gnrl.DATA][track_id] = person_info

        #                 # Remove track from dict after writing its data
        #                 del self.track_id_stats[track_id]

    def apply(self):

        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]
        self.update_dwell_stats_zonal_single_region(tracked_objects)

        # Method for visualizing output only
        #self.visualizer.show_custom_dt_new(frame, self.shrunken_polygon, self.bbox_radius_threshold, self.data)

        # Method for writing output video
        #self.visualizer.show_custom_dt_new_write_video(frame, self.shrunken_polygon, self.write_video, self.bbox_radius_threshold, self.data)        
        
        #self.visualizer.show_custom_dt(frame, self.data)
        #self.visualizer.draw_shrunken_polygon(frame, self.shrunken_polygon)
        return frame

       

