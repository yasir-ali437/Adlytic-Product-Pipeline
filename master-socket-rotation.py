import ctypes
import multiprocessing
import os
import pickle
from requests.exceptions import ConnectionError, ReadTimeout
import time
import traceback
from operator import itemgetter
import API_Utils
import collections
#from data_poster import DataPoster
from data_poster_heatmap_dwelltime_delay import DataPoster

from helper import Helper as hlp
from logger import log
from pipeline import Pipeline
#from profiler import do_cprofile
from enums import PRIORITY as pty, STATUS as status
import json

#import sys
import socketio
from datetime import datetime


#@do_cprofile # decorator for code profiling using cprofiler
def register_device():
    def write_token(data):
        sid = data.get('sid', '') + '\n'
        token = data.get('token', '')
        #token = "Bearer " + '\n' + token

        with open("authorization.txt", "w") as authorization_file:
            file_content = [sid, token]
            authorization_file.writelines(file_content)

    mac_address = hlp.get_mac_address()
    try:
        registered = False
        response_json = API_Utils.device_registration_api(mac_address)
        print("Mac address: ", mac_address)
        print("Response json: ", response_json)
        data = response_json.get('data', {})
        print("Data: ", data)
        #registered = data.get("status", False)
        registered = data.get("status", '')

        print("Registered: ", registered)

        if registered:
            write_token(data)
            API_Utils.refresh_token()
        
        with open('registered.pickle', 'wb') as file:
            pickle.dump(registered, file)    
    except:
        print("Reading registered from pickle")
        with open('registered.pickle', 'rb') as file:
            registered = pickle.load(file)
    finally:
        return registered

def run_child_process(function, args:tuple):
    p = multiprocessing.Process(target=function, args=args, daemon=True)
    p.start()
    print(f"ID of {function} process: ", p.pid)
    return p

def run_pipeline(component, cam_vid_path, cam_features, cam_sections, is_inside_count,cam_priority):
    print("------ Run pipeline called: --------")
    pipeline_status = running_processes[component]["status"]
    child_process = run_child_process(function=Pipeline.run, args=(pipeline_status, cam_vid_path, component, cam_features, cam_sections, is_inside_count,cam_priority))
    return child_process

def run_data_poster(component):
    print("##### Run data poster called: ###### ")
    data_poster_status = multiprocess_dict[component]["status"]
    child_process = run_child_process(function=DataPoster.main, args=(data_poster_status, ))
    return child_process

def handle_process_message(component_name):

    if component_name=='data_poster':
        component = multiprocess_dict.get(component_name)
        status = component.get("status")
        message = status.value
        if message != 'OK':
            #print(message)
            API_Utils.send_trackeback(traceback=message)
            status.value = 'OK'
            restart_components(component_names=[component_name])

    else:
        component = running_processes.get(component_name)
        status = component.get("status")
        message = status.value
        if message != 'OK':
            print("Pipeline Status Message: ",message)
            stop_process_and_start_new_process(component_name)
            # API_Utils.send_trackeback(traceback=message)
            # status.value = 'OK'

def handle_components_message(component_names:list):
    for component_name in component_names:
        #print("Handling component message for: ", component_name)
        handle_process_message(component_name=component_name)

def kill_process(process):
    process.terminate()
    print('Kill process with pid: ', process.pid)
    while process.is_alive():
        print('.', end='')
        time.sleep(0.005)
    
    process.join()

def kill_components(component_names:list):
    for component_name in component_names:
        process = multiprocess_dict.get(component_name, {}).get("process")
        try:
            kill_process(process=process)
        except:
            continue
    
    print(f"Components killed: {component_names}")
    
#@do_cprofile # decorator for code profiling using cprofiler
def init_components(component_names:list):
    for component_name in component_names:
        if component_name in running_processes:
            if component_name not in started_processes:

                cam_vid_path = running_processes[component_name]["cam_vid_path"]
                cam_features = running_processes[component_name]["camera_features"]
                cam_sections = running_processes[component_name]["camera_sections"]
                cam_priority = running_processes[component_name]["priority"]
                #sid = running_processes[component_name]["store_id"]
                #fid = running_processes[component_name]["floor_id"]
                is_inside_count = running_processes[component_name]["is_inside"]

                running_processes[component_name]["process"] = running_processes.get(component_name).get("init_function")\
                    (component_name, cam_vid_path, cam_features, cam_sections, is_inside_count,cam_priority)
                process = running_processes[component_name]["process"]
                process_id = process.pid

                running_processes[component_name]["process"] = process
                running_processes[component_name]["process_id"] = process_id
                running_processes[component_name]["camera_status"] = status.STARTED

                time.sleep(5)
                change_status = API_Utils.change_process_status(component_name, status.STARTED)
                #print("Change status: ", change_status)

                started_processes.append(component_name)

                time.sleep(1)

    print(f"Components started: {component_names}")
    print("Running processes: ", running_processes.keys())

def init_data_poster(component_names:list):
    for component_name in component_names:
        if component_name == "data_poster":
            multiprocess_dict[component_name]["process"] = multiprocess_dict.get(component_name).get("init_function")(component_name)

#@do_cprofile # decorator for code profiling using cprofiler
def restart_components(component_names):
    kill_components(component_names=component_names)
    init_components(component_names=component_names)
    print(f"Components restarted: {component_names}")

def get_config():
    print("-- GETTING SETTINGS --")
    CONFIG_JSON = API_Utils.get_config()
    # floor_cameras = {}
    all_cameras=[]

    if CONFIG_JSON is not None:
        floors = CONFIG_JSON.get('floors')

        for floor in floors:
            cam_ids = floor.get('camera_ids')
            fid = floor.get('fid')
            # floor_cameras[fid] = cam_ids

            for cam in cam_ids:
                cam['fid']=fid
                all_cameras.append(cam)

    else:
        print("-- Retrieving settings from local json --")

        jsonFile = "store_object.json"
        if os.path.isfile(jsonFile):
            with open(jsonFile, "r") as read_file:
                config_data = json.load(read_file)

                floors = config_data.get('floors')
 
                for floor in floors:
                    cam_ids = floor.get('camera_ids')
                    fid = floor.get('fid')

                    # floor_cameras[fid] = cam_ids
                    for cam in cam_ids:
                        cam['fid']=fid
                        all_cameras.append(cam)

    all_cameras=sorted(all_cameras, key=itemgetter('priority')) 
    result = collections.defaultdict(list)
    for d in all_cameras:
        result[d['priority']].append(d)
      
    result_list = list(result.values()) 

    fixed=sorted(result_list[0], key=itemgetter('status'), reverse=True) 
    rotate=sorted(result_list[1], key=itemgetter('status'), reverse=True) 

    return fixed+rotate 

def stop_process(cid):
    print("Stop process called for cid: ", cid)
    process = running_processes[cid].get('process')

    process.terminate()
    #print('Kill process with pid: ', process.pid)
    while process.is_alive():
        print('.', end='')
        time.sleep(0.005)
    
    process.join()

    change_status = API_Utils.change_process_status(cid, status.STOPPED)
    #print("Change status: ", change_status)

    del running_processes[cid]
    component_names.remove(cid)
    started_processes.remove(cid)
    print("Stopped process successfully: ", cid)

def stop_process_and_start_new_process(cid):
    if(waiting_processes):
        print("Stop process called for cid: ", cid)
        process = running_processes[cid].get('process')

        process.terminate()
        #print('Kill process with pid: ', process.pid)
        while process.is_alive():
            print('.', end='')
            time.sleep(0.005)
        
        process.join()

        cid_new=list(waiting_processes.items())[0][0]
        running_processes[cid_new]=waiting_processes[cid_new]
        del waiting_processes[cid_new]
        
        change_status = API_Utils.change_process_status(cid, status.START)

        del running_processes[cid]
        component_names.remove(cid)
        started_processes.remove(cid)

        init_components(component_names=[cid_new])
        component_names.append(cid_new)

        print("Stopped process successfully: ", cid)
    else:
        print("Stop process called for cid: ", cid," but not activated due to empty waiting processs")

def populate_processes_dict():
    cameras = get_config()
    if len(cameras) > 0:
        for camera in cameras:
            if "status" in camera and "priority" in camera:

                cid = camera.get("cid")
                fid = camera.get("fid")
                camera_status = camera.get("status")
                camera_priority = camera.get('priority')
                camera_videos_path = camera.get('ip')
                camera_features = camera.get('features')
                camera_sections = camera.get('sections')

                # Check for START/STARTED camera status
                if (camera_status == status.START or camera_status == status.STARTED) and camera_priority == pty.FIXED:
                    # If we have space in running processes, add to its queue
                    if cid not in running_processes:
                        if len(running_processes) < max_running_processes:   
                            running_processes[cid] = {"camera_status": camera_status, "priority": camera_priority, "process": None, "process_id": None, 
                            "init_function" : run_pipeline, "status": manager.Value(ctypes.c_wchar_p, "OK"), "cam_vid_path": camera_videos_path,
                            "store_id": sid, "floor_id": fid, "camera_features": camera_features, "camera_sections": camera_sections, "is_inside": count_inside}
                            
                            component_names.append(cid)

                            if cid in waiting_processes:
                                del waiting_processes[cid]
                        
                        # If we don't have space in running processes, then add to waiting queue
                        else:
                            waiting_processes[cid] = {"camera_status": camera_status, "priority": camera_priority, "process": None, "process_id": None, 
                            "init_function" : run_pipeline, "status": manager.Value(ctypes.c_wchar_p, "OK"), "cam_vid_path": camera_videos_path,
                            "store_id": sid, "floor_id": fid, "camera_features": camera_features, "camera_sections": camera_sections, "is_inside": count_inside}
                    else:
                        print("Camera process already running: ", cid)
                        pass

                # Processes with rotate priority
                if (camera_status == status.START or camera_status == status.STARTED) and camera_priority == pty.ROTATE:
                    
                    if cid not in running_processes:
                        if len(running_processes) < max_running_processes:
                            running_processes[cid] = {"camera_status": camera_status, "priority": camera_priority, "process": None, "process_id": None, 
                            "init_function" : run_pipeline, "status": manager.Value(ctypes.c_wchar_p, "OK"), "cam_vid_path": camera_videos_path,
                            "store_id": sid, "floor_id": fid, "camera_features": camera_features, "camera_sections": camera_sections, "is_inside": count_inside}

                            component_names.append(cid)
                            if cid in waiting_processes:
                                del waiting_processes[cid]
                        else:
                            waiting_processes[cid] = {"camera_status": camera_status, "priority": camera_priority, "process": None, "process_id": None, 
                            "init_function" : run_pipeline, "status": manager.Value(ctypes.c_wchar_p, "OK"), "cam_vid_path": camera_videos_path,
                            "store_id": sid, "floor_id": fid, "camera_features": camera_features, "camera_sections": camera_sections, "is_inside": count_inside}

                    else:
                        print("Camera process already running: ", cid)
                        pass
                

                if camera_status == status.STOP:
                    if cid in running_processes:
                        print("Stopping process with cid: ", cid)
                        stop_process(cid)

        init_components(component_names=component_names)

        #print(running_processes)
        print("Waiting processes: ", waiting_processes.keys())
        return True
    else:
        return False

def main():

    init_data_poster(component_names=component_names)

    while True:

        try:
            status = populate_processes_dict()
            time.sleep(5)
            if not status:
                continue

            handle_components_message(component_names=component_names)

        except ConnectionError as e:
            print("new connection error exception generated")
        except ReadTimeout as e: 
            print("Master ReadTimeout")
        except Exception as e:
            try:
                error = traceback.format_exc()
                log("Master").error(error)
                print("exception", error)

                #API_Utils.send_trackeback(traceback=error)
                
                restart_components(component_names=component_names)
            except Exception as e:
                error = traceback.format_exc()
                log("Master").error(error)

if __name__ == "__main__":

    registered = False
    while not registered:
        try:
            time.sleep(1)
            registered = register_device()
        except: 
            error = traceback.format_exc()
            print("exception", error)
            continue

    CONFIG_JSON = API_Utils.get_config()

    # id = 0
    # if len(sys.argv) > 1:
    #     id = sys.argv[1]

    debug = False
    isConnected = hlp.is_internet_available(debug=debug)

    retries = 0
    connects = 0
    errors = 0
    disconnects = 0
    reason = 'machine'
    reason1= ''
    # standard Python
    sio = socketio.Client()
    @sio.event
    def connect():
        global isConnected
        global connects
        # isConnected = True

        # print(data1)
        connects = connects + 1
        if connects != 1:
            print(reason)
            sio.emit('connectionMessage', {'time': datetime.now().strftime("%d/%m/%Y %H:%M:%S"), 'connects': connects,"reason":reason ,'disconnects': disconnects, 'errors': errors,'sid':CONFIG_JSON['sid'],"connect":isConnected})
        # if connects !=1 and disconnected:
        #     reason1 = 'machine'
        #     sio.emit('connectionMessage', {'id': id,'time': datetime.now().strftime("%d/%m/%Y %H:%M:%S"), 'connects': connects,"reason":reason1 ,'disconnects': disconnects, 'errors': errors,'sid':CONFIG_JSON['sid'],"connect":check})
        
        print("Machine connected!")

    @sio.event
    def connect_error(data):
        global isConnected
        global errors
        global reason
        reason = 'internet'
        errors = errors + 1
        # isConnected = False
        print("Machine connection failed!")

    @sio.event
    def disconnect():
        global isConnected
        # isConnected = False
        # print(isConnected)
        global reason 
        reason = 'machine'
        global disconnects
        disconnects = disconnects + 1
        print("Machine disconnected!")

    @sio.event
    def message(data):
        print('I received a message!')

    @sio.on('successfullyConnected')
    def on_message(data):
        
        print(data)

    #URL = 'https://api.adlytic.ai/'
    URL = 'https://devapi.adlytic.ai/'
    sio.connect(URL,wait_timeout=15)

    if isConnected:
        
        # reason = 'internet'
        time.sleep(10)
        # if check == False:
        # sio.emit('chat_message', {'sid':"61e115e94264e39d2095c4d3","connect":True})
        # print("Connected again!!!")
        sio.emit('connectionMessage', {'time': datetime.now().strftime("%d/%m/%Y %H:%M:%S"), 'connects': connects,"reason":reason ,'disconnects': disconnects, 'errors': errors,'sid':CONFIG_JSON['sid'],"connect":isConnected})
        
    else:

        print("Not sending messages")
        try:
            sio.connect(URL)
        except:
            print(f"Exception while connecting to host, retrying in {10} seconds")

    component_names = []

    # Dict maintaining currently running processes
    running_processes = {}

    # Dict maintaining currently waiting processes
    waiting_processes = {}

    started_processes = []

    cid = None
    max_running_processes = None
    count_inside = False

    cid_content = {}

    # Commented out due to socket code
    #CONFIG_JSON = API_Utils.get_config()
    if CONFIG_JSON is not None:

        #print(CONFIG_JSON)

        jsonFile = open("store_object.json", "w")
        json_object = json.dumps(CONFIG_JSON, indent=2)
        jsonFile.write(json_object)

        sid = CONFIG_JSON.get('sid')
        max_running_processes = int(CONFIG_JSON.get('gpu_capacity'))
        count_inside = CONFIG_JSON.get('countInside')
        floors = CONFIG_JSON.get('floors')

        floor_cameras = {}
        for floor in floors:
            cam_ids = floor.get('camera_ids')
            fid = floor.get('fid')
            floor_cameras[fid] = cam_ids

        for fid, cameras in floor_cameras.items():
            if len(cameras) > 0:
                for cam in cameras:
                    cid = cam.get("cid")
                    cid_content[cid] = {
                        "sid": sid,
                        "fid": fid
                    }
            else:
                pass

        cid_json_object = json.dumps(cid_content, indent=2)

        with open("/opt/camera_authorization.json", mode='w') as f:
               f.write(cid_json_object)

    else:
        print("-- Retrieving settings from local json --")
        jsonFile = "store_object.json"
        if os.path.isfile(jsonFile):
            with open(jsonFile, "r") as read_file:
                config_data = json.load(read_file)

                sid = config_data.get('sid')
                max_running_processes = int(config_data.get('gpu_capacity'))
                count_inside = config_data.get('countInside')
                floors = config_data.get('floors')

                floor_cameras = {}
                for floor in floors:
                    cam_ids = floor.get('camera_ids')
                    fid = floor.get('fid')
                    floor_cameras[fid] = cam_ids

                for fid, cameras in floor_cameras.items():
 
                    if len(cameras) > 0:
                        for cam in cameras:
                            cid = cam.get("cid")
                            cid_content[cid] = {
                                "sid": sid,
                                "fid": fid
                            }
                    else:
                        pass

                cid_json_object = json.dumps(cid_content, indent=2)
                with open("/opt/camera_authorization.json", mode='w') as f:
                    f.write(cid_json_object)

    multiprocess_dict = {}
    manager = multiprocessing.Manager()

    multiprocess_dict["data_poster"] = {
            "process" : None, 
            "status" : manager.Value(ctypes.c_wchar_p, "OK"),
            "init_function" : run_data_poster}

    component_names.append("data_poster")
         
    main()
