import requests
import json
from shapely.geometry import Polygon
from helper import Helper as hlp
import datetime
from enums import COLOR as cl


#HEATMAP_URL = "https://devapi.adlytic.ai/hcache/insert" # receives single payload
#HEATMAP_URL = "https://devapi.adlytic.ai/hcache/insertArray" # receives list of payloads

# URLS for devapi
BASE_URL = "https://devapi.adlytic.ai/"
HEATMAP_URL = "https://devapi.adlytic.ai/hcache/dataInsertNew"
DWELLTIME_URL = "https://devapi.adlytic.ai/dtcache/cacheInsert"
DWELLTIME_SLOTS_URL = "https://devapi.adlytic.ai/dwelltime/rawData"

# URLS for production API
# BASE_URL = "https://api.adlytic.ai/"
# HEATMAP_URL = "https://cache.adlytic.ai/hcache/dataInsertNew"
# DWELLTIME_URL = "https://api.adlytic.ai/dtcache/cacheInsert"
# DWELLTIME_SLOTS_URL = "https://api.adlytic.ai/dwelltime/rawData"

DEVICE_REGISTRATION_URL = BASE_URL
STATUS_URL = BASE_URL + "settings/me"
UPDATE_STATUS_URL = BASE_URL + "settings/status"
FRAME_URL = BASE_URL + "media/image"
POLYGON_URL = STATUS_URL
SEND_FRAME_URL_ENDPOINT = BASE_URL + "settings/updateUrl"
SEND_TRACEBACK_ENDPOINT = BASE_URL + "traceback"
DATA_POSTER_URL_FOOTFALL = BASE_URL + 'footfall'
#DATA_POSTER_URL_DWELL = BASE_URL + 'dwelltime'
#DATA_POSTER_URL_HEATMAP = BASE_URL + 'heatmap'
CONFIG_URL = BASE_URL + "spaces/getConfiguration"

PROCESS_STATUS_UPDATE_URL = BASE_URL + "cameras/updateStatus/"

token = hlp.get_authentication_token()
HEADERS = { 'Authorization': token, 'Content-Type': 'application/json'}
FRAME_HEADERS = { 'Authorization': token} #, 'Content-Type': 'application/json'}
payload={}

def refresh_token():
    global token
    token = hlp.get_authentication_token()

def get_headers(frame=False):
    token = hlp.get_authentication_token()
    if frame:
        headers = { 'Authorization': token}
    else:
        headers = { 'Authorization': token, 'Content-Type': 'application/json'}
    return headers

def get_status_from_api(url=STATUS_URL):
    return requests.request("GET", url, headers=get_headers(), data=payload, timeout=10)

def change_status_from_api(url=UPDATE_STATUS_URL):
    return requests.request("POST", url, headers=get_headers(), data=payload, timeout=10)

def change_process_status(cid, status, url=PROCESS_STATUS_UPDATE_URL):
    #print("Change status called: ", cid, status)
    url = url + cid
    #print("URL: ", url)
    json_body = json.dumps({"status": status})
    return requests.request("PUT", url, headers=get_headers(), data=json_body, timeout=10)

def fetch_stream_url_from_api(url=POLYGON_URL):
    response = requests.request("GET", url, headers=get_headers(), timeout=10)

    print("fetch_stream_url_from_api", response.text)
    response_json = response.json()
    data = response_json.get("data", {})
    if isinstance(data, list):
        data = {}
    ready = data.get("ready", False)
    stream_link = None
    if ready or data:
        stream_link = data.get("stream")

    return stream_link

def get_config(url=CONFIG_URL):
    payload = {}
    response = {}
    try:
        token = hlp.get_authentication_token()
        headers = { 'Authorization': token}
        response = requests.request("GET", url, headers=headers, data=payload, timeout=10)
        #print("RESPONSE---", response.json())

        return response.json()
    except Exception as e:
        print(e)
        return None

def get_polygons_for_region_algo(url=POLYGON_URL):
    def fetch_polygons_from_api(response_json):
        data = response_json["data"]
        if isinstance(data, list):
            data = {}
        ready = data.get("ready", False)
        entry, exit = [], []
        entry = data.get("entry", [])
        exit = data.get("exit", [])

        entry = [(point['x'], point['y']) for point in entry]
        exit = [(point['x'], point['y']) for point in exit]

        # if not (entry and exit):
        #     ready = False

        return ready, entry, exit

    def fetch_queues_from_api(response_json):
        data = response_json["data"]
        if isinstance(data, list):
            data = {}

        queues = data.get("queue", {})
        for queue_id, queue in queues.items():
            queue = [(point['x'], point['y']) for point in queue]
            queue = Polygon(queue)
            queues[queue_id] = queue

        return queues

    polygon_regions = []

    response = requests.request("GET", url, headers=get_headers(), timeout=10)
    print("get_polygons_for_region_algo", response.text)
    response_json = response.json()
    is_queue = response_json["data"].get('queue', False)
    if not is_queue:
        ready, entry_points, exit_points = fetch_polygons_from_api(response_json)
        entry_polygon = Polygon(entry_points)
        exit_polygon = Polygon(exit_points)
        region_id = 1

        polygon_regions.append({
            "entry_polygon": entry_polygon,
            "exit_polygon": exit_polygon,
            "ready": ready,
            "region_id": region_id
        })

        entry_exit_metavars = {"entry_exit_regions": polygon_regions}

    else:
        queues = fetch_queues_from_api(response_json)
        entry_exit_metavars = {"entry_exit_regions": queues}


    return entry_exit_metavars

def get_points_for_line_algo():
    return [[204,584], [746,613]]

def device_registration_api(mac_address):
    url = DEVICE_REGISTRATION_URL + "macNew"
    payload = json.dumps({
        "mac_address": mac_address
    })
    headers = {
        'Content-Type': 'application/json'
    }
    response = requests.request("POST", url, headers=headers, data=payload, timeout=10)
    response_json = response.json()
    return response_json

def data_poster_api_footfall(payloads): # footfall
    response = requests.post(DATA_POSTER_URL_FOOTFALL, json=payloads, headers=get_headers(), timeout=3)
    return response

def data_poster_api_dwell(payloads): # dwell
    response = requests.post(DWELLTIME_URL, json=payloads, headers=get_headers(), timeout=3)
    return response

def data_poster_api_dwell_slots_data(payloads): # dwell slots
    response = requests.post(DWELLTIME_SLOTS_URL, json=payloads, headers=get_headers(), timeout=3)
    return response

def data_poster_api_heatmap(payloads): # heatmap
    # print("payloads", payloads)
    response = requests.post(HEATMAP_URL, json=payloads, headers=get_headers(), timeout=30) # configure timeout (s)
    # print("response", response)
    return response

def send_frame_url(frame_url="", url=SEND_FRAME_URL_ENDPOINT):
    frame_url_payload = json.dumps({
    "url": frame_url
    })
    response = requests.request("POST", url, headers=get_headers(), data=frame_url_payload, timeout=10)
    print(response.json())

def send_frame(frame_path:str):
    payload={}
    frame_name = frame_path.split('/')[-1]
    print(frame_path)
    files=[
    ('',(frame_name,open(frame_path,'rb'),'image/jpeg'))
    ]
    # files= {'image': (frame_name,open(frame_path,'rb'),'multipart/form-data',{'Expires': '0'}) }
    # with requests.Session() as s:
    #     r = s.post(url,files=files)
    #     print(r.status_code)
    print(FRAME_URL)
    response = requests.request("POST", FRAME_URL, headers=get_headers(frame=True), files=files, timeout=20)
    response_json = response.json()
    print("response.status_code", response.status_code)
    print("send_frame", response.text)
    
    frame_url = response_json.get("data", {}).get("url", "")
    send_frame_url(frame_url=frame_url)

def send_trackeback(url=SEND_TRACEBACK_ENDPOINT, traceback=""):
    time_now = str(datetime.datetime.now()).replace(' ', 'T') + 'Z'
    payload = json.dumps({
        "log": traceback,
        "sources": "",
        "T": time_now,
        "status": ""
    })
    response = requests.request("POST", url, headers=get_headers(), data=payload, timeout=10)
    # print("RESPONSE", response.text)
    response_json = response.json()
    print()
    print(cl.FAIL + "send_trackeback" + cl.ENDC)
    print(response_json)
    print()
    return response_json