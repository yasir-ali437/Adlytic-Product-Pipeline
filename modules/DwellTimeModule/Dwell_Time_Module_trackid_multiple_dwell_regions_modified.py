import cv2 , math
from shapely.geometry import Point, Polygon
import os
from skill import Skill
from memory import Memory
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer
from objects import Objects as obj
from datetime import timedelta
from helper import Helper as hlp

class Zonal_Footfall_Dwell_Module(Skill):

    def __init__(self, stream_id):

        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)
        self.dt_region = self.data[gnrl.POLYGON].get('dt')
        self.dwell_regions = self.extract_multiple_dwell_regions(self.dt_region)

        self.video_time_stamp = None
        self.track_id_stats = {}
        self.posted={}

        args = hlp.build_argparser()
        self.visualize = args.visualize
        self.write_output = args.write_output
        self.vid_writepath = args.vid_writepath
        self.video_format = args.video_format
            
        if self.visualize or self.write_output:
            self.visualizer = Visualizer(stream_id)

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

        p_en = Polygon(list(zip(x_en, y_en)))

        return sec_id, p_en, coords

    def extract_multiple_dwell_regions(self, dt_regions): 
        dwell_regions = []

        for dt_region in dt_regions:
            cam = dt_region.get('cam')
            sec_id = dt_region.get('sec_id')
            dwell_thres = dt_region.get('dwellThreshold')

            x_en = []
            y_en = []

            for i in cam:
                x_en.append(list(i.values())[0])
                y_en.append(list(i.values())[1])

            p_dt = Polygon(list(zip(x_en, y_en)))

            dwell_regions.append({
                "sec_id": sec_id,
                "polygon": p_dt,
                "dwell_thres": dwell_thres
            })

        return dwell_regions
    

    def update_dwell_stats_zonal_multiple_region(self, tracked_objects):

        if self.data[gnrl.FRAME_COUNT] == 1:
            self.video_time_stamp = self.data[gnrl.VIDEO_TIMESTAMP]

        self.video_time_stamp += timedelta(seconds=(1/(self.data[gnrl.VIDEO_FPS])))

        self.current_tracks = []
        self.ct_lc = {}
        #similarity_dict = {}
        person_info = None

        wait_timer_frames = 10
        video_fps = self.data[gnrl.VIDEO_FPS]

        # Wait for 5 secs after person leaves dwell region and then write record
        wait_timer_frames = int(video_fps * wait_timer_frames)

        current_track_ids={}
        for dt_record in self.dwell_regions:
            current_track_ids[dt_record['sec_id']]=[]

        for track in tracked_objects:

            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            lower_center_xy = (int(((xmax - xmin)/2) + xmin), ymax) 
            lower_center = Point(lower_center_xy)
            identity = track.track_id

            # person_info = self.data[gnrl.PERSON_OBJECTS][identity]
            for dt_record in self.dwell_regions:
                if dt_record['polygon'].contains(lower_center):
                    current_track_ids[dt_record['sec_id']].append(identity)
            
        for dt_record in self.dwell_regions:
            try:
                self.track_id_stats[dt_record['sec_id']]['P']=self.track_id_stats[dt_record['sec_id']]['C']
                self.track_id_stats[dt_record['sec_id']]['C']=current_track_ids[dt_record['sec_id']]

                temp=[elem for elem in self.track_id_stats[dt_record['sec_id']]['P'] if elem not in self.track_id_stats[dt_record['sec_id']]['C'] ] 
                self.track_id_stats[dt_record['sec_id']]['backup_ids']=self.track_id_stats[dt_record['sec_id']]['backup_ids']+[elem for elem in temp if elem not in self.track_id_stats[dt_record['sec_id']]['backup_ids'] ]
                self.track_id_stats[dt_record['sec_id']]['backup_ids']=[elem for elem in self.track_id_stats[dt_record['sec_id']]['backup_ids'] if self.track_id_stats[dt_record['sec_id']][elem]['safe_exit']!=True and self.track_id_stats[dt_record['sec_id']][elem]['posted']==False ]
            except:
                self.track_id_stats[dt_record['sec_id']]={}
                self.track_id_stats[dt_record['sec_id']]['P']=current_track_ids[dt_record['sec_id']]
                self.track_id_stats[dt_record['sec_id']]['C']=current_track_ids[dt_record['sec_id']]
                self.track_id_stats[dt_record['sec_id']]['backup_ids']=[]
                self.track_id_stats[dt_record['sec_id']]['logs']={}

        for track in tracked_objects:

            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            lower_center_xy = (int(((xmax - xmin)/2) + xmin), ymax) 
            xx=int(((xmax - xmin)/2) + xmin)
            yy=ymax
            lower_center = Point(lower_center_xy)
            identity = track.track_id

            for dt_record in self.dwell_regions:
                if dt_record['polygon'].contains(lower_center):
                    try:
                        self.track_id_stats[dt_record['sec_id']]['region_array'].index(identity)

                    except:
                        try:
                            self.track_id_stats[dt_record['sec_id']]['region_array'].append(identity)
                        except:
                            # self.track_id_stats[dt_record['sec_id']]={}
                            self.track_id_stats[dt_record['sec_id']]['region_array']=[]
                            self.track_id_stats[dt_record['sec_id']]['region_array'].append(identity)

                    try:
                        self.track_id_stats[dt_record['sec_id']][int(identity)]['time']=self.track_id_stats[dt_record['sec_id']][int(identity)]['time']+1/video_fps
                        self.track_id_stats[dt_record['sec_id']][int(identity)]['center']=[xx,yy]
                    except:
                        
                        try:

                            # self.frame_array.index(identity)
                            self.track_id_stats[dt_record['sec_id']]['frame_array'].index(identity)
                            # self.track_id_stats[dt_record['sec_id']]={}
                            self.track_id_stats[dt_record['sec_id']][int(identity)]={}
                            self.track_id_stats[dt_record['sec_id']][int(identity)]['safe_entry']=True
                            self.track_id_stats[dt_record['sec_id']][int(identity)]['safe_exit']=False
                            self.track_id_stats[dt_record['sec_id']][int(identity)]['time']=1/video_fps
                            self.track_id_stats[dt_record['sec_id']][int(identity)]['center']=[xx,yy]
                            self.track_id_stats[dt_record['sec_id']][int(identity)]['wait_timer']=0
                            self.track_id_stats[dt_record['sec_id']][int(identity)]['posted']=False

                        except:
                            try:
                                prev_v=[elem for elem in self.track_id_stats[dt_record['sec_id']]['backup_ids'] if elem not in self.track_id_stats[dt_record['sec_id']]['C'] ]

                                tempDict={}
                                tempArr=[]

                                if(len(prev_v)!=0):
                                    for p_id in prev_v:
                                        dist = math.dist([xx,yy],self.track_id_stats[dt_record['sec_id']][p_id]['center'])
                                        tempDict[dist]=p_id
                                        tempArr.append(dist)

                                    self.track_id_stats[dt_record['sec_id']][int(identity)] = self.track_id_stats[dt_record['sec_id']].pop(tempDict[min(tempArr)])
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['time']=self.track_id_stats[dt_record['sec_id']][int(identity)]['time']+1/video_fps
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['center']=[xx,yy]
                                    self.track_id_stats[dt_record['sec_id']]['backup_ids'].remove(tempDict[min(tempArr)])
                                    self.track_id_stats[dt_record['sec_id']]['logs'][tempDict[min(tempArr)]]=int(identity)
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['wait_timer']=0
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['posted']=False

                                else:
                                    # self.track_id_stats[dt_record['sec_id']]={}
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]={}
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['safe_entry']=False
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['safe_exit']=False
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['time']=1/video_fps
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['center']=[xx,yy]
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['wait_timer']=0
                                    self.track_id_stats[dt_record['sec_id']][int(identity)]['posted']=False

                            except:
                                # self.track_id_stats[dt_record['sec_id']]={}
                                self.track_id_stats[dt_record['sec_id']][int(identity)]={}
                                self.track_id_stats[dt_record['sec_id']][int(identity)]['safe_entry']=False
                                self.track_id_stats[dt_record['sec_id']][int(identity)]['safe_exit']=False
                                self.track_id_stats[dt_record['sec_id']][int(identity)]['time']=1/video_fps
                                self.track_id_stats[dt_record['sec_id']][int(identity)]['center']=[xx,yy]
                                self.track_id_stats[dt_record['sec_id']][int(identity)]['wait_timer']=0
                                self.track_id_stats[dt_record['sec_id']][int(identity)]['posted']=False

                else:
                    try:
                        # self.frame_array.index(identity)
                        self.track_id_stats[dt_record['sec_id']]['frame_array'].index(identity)

                    except:
                        try:
                            self.track_id_stats[dt_record['sec_id']]['frame_array'].append(identity)
                        except:
                            self.track_id_stats[dt_record['sec_id']]['frame_array']=[]
                            self.track_id_stats[dt_record['sec_id']]['frame_array'].append(identity)

                        # self.frame_array.append(identity)

                    try:
                        self.track_id_stats[dt_record['sec_id']]['region_array'].index(identity)
                        try:
                            self.track_id_stats[dt_record['sec_id']][int(identity)]['safe_exit']=True
                        except:
                            continue

                    except:
                        continue

        for dt_record in self.dwell_regions:
            try:
                ids=list(self.track_id_stats[dt_record['sec_id']].keys())

                for id in ids:
                    if isinstance(id, int)==True:
                        if self.track_id_stats[dt_record['sec_id']][id]['posted']==True:
                            # print("About to pop", id, ids)
                            self.track_id_stats[dt_record['sec_id']].pop(id)
                        elif(self.track_id_stats[dt_record['sec_id']][id]['wait_timer']>=wait_timer_frames and self.track_id_stats[dt_record['sec_id']][id]['posted']==False) and self.track_id_stats[dt_record['sec_id']][id]['time'] < dt_record['dwell_thres']:
                            self.track_id_stats[dt_record['sec_id']].pop(id)
                            self.track_id_stats[dt_record['sec_id']]['backup_ids'].remove(id)

                if(self.data[gnrl.FRAME_COUNT]== self.data[gnrl.VIDEO_FRAMES]):
                    for key, value in self.track_id_stats[dt_record['sec_id']].items():
                        if isinstance(key, int)==True and self.track_id_stats[dt_record['sec_id']][key]['time'] > dt_record['dwell_thres'] and self.track_id_stats[dt_record['sec_id']][key]['posted']==False:
                            try:
                                cid = self.data[gnrl.CID]
                                person_info = obj.create_person_object(cid, id=key, T=self.video_time_stamp, MK=-1, EMP=0)
                                person_info[gnrl.sec] = dt_record['sec_id']
                                person_info[gnrl.dt] = self.track_id_stats[dt_record['sec_id']][key]['time']
                                person_info[gnrl.SKILL] = 'dwelltime'
                                self.data[gnrl.DATA].append(person_info)
                                self.track_id_stats[dt_record['sec_id']][key]['posted']=True
                                # del self.track_id_stats[dt_record['sec_id']][key]
                            except:
                                continue
                else:
                    for key, value in self.track_id_stats[dt_record['sec_id']].items():
                        if isinstance(key, int)==True and key not in self.track_id_stats[dt_record['sec_id']]['C']:
                            try:
                                self.track_id_stats[dt_record['sec_id']][key]['wait_timer']+=1
                                if(self.track_id_stats[dt_record['sec_id']][key]['wait_timer']>=wait_timer_frames and self.track_id_stats[dt_record['sec_id']][key]['posted']==False) and self.track_id_stats[dt_record['sec_id']][key]['time'] > dt_record['dwell_thres']:
                                    cid = self.data[gnrl.CID]
                                    person_info = obj.create_person_object(cid, id=key, T=self.video_time_stamp, MK=-1, EMP=0)
                                    # person_info = self.data[gnrl.PERSON_OBJECTS][key]
                                    person_info[gnrl.sec] = dt_record['sec_id']
                                    person_info[gnrl.dt] = self.track_id_stats[dt_record['sec_id']][key]['time']
                                    person_info[gnrl.SKILL] = 'dwelltime'
                                    self.data[gnrl.DATA].append(person_info)
                                    self.track_id_stats[dt_record['sec_id']][key]['posted']=True
                                    # del self.track_id_stats[dt_record['sec_id']][key]
                            except:
                                continue
                        else:
                            if isinstance(key, int)==True:
                                try:
                                    self.track_id_stats[dt_record['sec_id']][key]['wait_timer']=0
                                except:
                                    continue
            except:
                continue

    def apply(self):

        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]
        self.update_dwell_stats_zonal_multiple_region(tracked_objects)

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

            self.visualizer.write_custom_dt_multiple_region(frame, self.write_video, self.data)

        if self.visualize:    
            self.visualizer.show_custom_dt_multiple_region(frame, self.data)

        return frame

       

