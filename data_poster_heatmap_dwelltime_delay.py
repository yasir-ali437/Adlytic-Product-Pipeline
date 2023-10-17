import sqlite3
import enum
import requests
import urllib.request
import time
import datetime
import sys
import os
import traceback
from helper import Helper as hlp
#import threading
import API_Utils
from ast import literal_eval
import math

# from stopit import threading_timeoutable as timeoutable
from requests.exceptions import ConnectionError, Timeout, ReadTimeout


class QueryType(enum.Enum):
   SELECT   = 'SELECT'
   WRITE    = 'WRITE'
   DELETE   = 'DELETE'

def is_internet_available(is_internet=True, debug=False):
    # TODO 2 replace google with server IP
    # TODO 2 DOS attack proof for Server IPs @aleem
    try: 
        urllib.request.urlopen('https://www.google.com', timeout=10)

    except Exception as e: 
        is_internet = False

    finally:
        if debug: 
            print("is_internet_available: " + str(is_internet))
        
        return is_internet

def is_sqlite_connected(con=None):
    try:
        con.cursor()
        return True
    
    except Exception as ex:
         return False
    
class DataPoster:
    def __init__(self, db_name, max_records=1000):
        self.db_name        = db_name
        self.max_records    = max_records
        self.con            = None
        self.req_res_info   = {'request': 0, 'successful':0, 'connection_error':0, 'read_timeout': 0, 'exception': 0}
    def get_local_db_con(self):
        con = sqlite3.connect(self.db_name)
        con.row_factory = DataPoster._dict_factory
        print("Connected to SQLite db: " + self.db_name)
        return con
    def close_local_db_con(self, debug=False):
        if debug: print('Closing sqlite db connection')
        try: self.con.close()
        except: print('Could not close connection')
 
    def read_limited_data(self, con, table_name, skill, row_size, debug=False):
        sql_query = "SELECT * FROM " + table_name + " WHERE SKILL == '" + str(skill) + "' LIMIT " + str(row_size) +";"
        res = self.execute_query(QueryType.SELECT, debug=debug, con=con, sql_query=sql_query)
        return res

    def read_footfall_data(self, con, table_name, row_size, debug=False):
        sql_query   = "SELECT * FROM " + table_name + " WHERE SKILL = 'footfall'" + " LIMIT " + str(row_size) +";"
        res = self.execute_query(QueryType.SELECT, debug=debug, con=con, sql_query=sql_query)
        return res

    def read_heatmap_data(self, con, table_name, row_size, debug=False):
        sql_query = "SELECT sid, fid, cid, T, x, y, COUNT(xy) as v FROM " + table_name + " GROUP BY xy" + " LIMIT " + str(row_size) +";"
        res = self.execute_query(QueryType.SELECT, debug=debug, con=con, sql_query=sql_query)
        return res

    def read_dwelltime_data(self, con, table_name, row_size, debug=False):
        sql_query = "SELECT sid, fid, cid, sec, GD,strftime('%H',T) as h, strftime('%Y-%m-%d',T) as T, COUNT(skill) as footfall, \
            AVG(dt) as dt FROM " + table_name + " WHERE SKILL = 'dwelltime' GROUP BY strftime ('%Y-%m-%d %HH',T)" + " LIMIT " + str(row_size) +";"
        res = self.execute_query(QueryType.SELECT, debug=debug, con=con, sql_query=sql_query)
        return res
    
    def read_dwelltime_raw_data(self, con, table_name, row_size, debug=False):
        sql_query = "SELECT id, sid, fid, cid, sec, T, dt FROM " + table_name + " WHERE SKILL = 'dwelltime'" + " LIMIT " + str(row_size) +";"
        res = self.execute_query(QueryType.SELECT, debug=debug, con=con, sql_query=sql_query)
        return res

    def delete_data(self, con, table_name, keys, values, debug=False):
        if len(values) == 0: return True
        sql_query = "DELETE from " + table_name +  " WHERE ("
        for key in keys: sql_query += str(key) + ','
        sql_query = sql_query[:-1]; sql_query += ') IN (VALUES '
        for value in values: sql_query = sql_query + '('+ str(value[0]) + ' ,' + str(value[1]) + '),'
        sql_query = sql_query[:-1]; sql_query += ');'
        
        return self.execute_query(QueryType.DELETE, debug=debug, con=con, sql_query=sql_query, keys=keys, values=values) 

    def write_fake_data(self,con, table_name, keys, values, debug=False):
        sql_query = "INSERT INTO " + table_name + " ( "
        for key in keys: sql_query += str(key) + ','
        sql_query = sql_query[:-1]; sql_query += ') VALUES ('
        for value in values: sql_query = sql_query + str(value) + ','
        sql_query = sql_query[:-1]; sql_query += ');'
        return self.execute_query(QueryType.WRITE, debug=debug, con=con, sql_query=sql_query)

    def execute_query(self, query_type: QueryType , executed=True, debug=False, **params):
        con = params['con']
        cur = con.cursor()
        try:
            with con:
                result = cur.execute(params['sql_query'])
                if query_type is QueryType.SELECT: executed = cur.fetchall()
                else: executed = True if result.rowcount > 0 else False
        except: executed = False
        finally:
            if debug and type(executed) is False:
                print('QueryType:           {}'.format(query_type))
                print('Status:              Failed')
            elif debug: 
                pass
                #print('Status:              Successful')
            cur.close()
            return executed

    def post_footfall_data_to_api(self, payloads, debug=False):
        posted = False
        if len(payloads) == 0: return posted

        try:
            self.req_res_info['request'] += 1
            footfall_payload =  []

            for payload in payloads:
                if payload.get('SKILL') == 'footfall':
                    footfall_payload.append(payload)
               
            if len(footfall_payload) > 0:
                response = API_Utils.data_poster_api_footfall(footfall_payload)

            if debug:
                print("PAYLOAD", payloads)
                print("RESPONSE", response.text)

            posted = True if response.status_code == requests.codes.ok else False
            self.req_res_info['successful'] += 1

        except ReadTimeout as e:        
            self.req_res_info['read_timeout'] += 1
        except ConnectionError as e:    
            self.req_res_info['connection_error'] += 1
        except Exception as e:          
            print("e",e)
            self.req_res_info['exception'] += 1
        finally:
            if debug: 
                print("post_footfall_data_to_api:    {}\nreq_res_info:        {}\n".format(posted, self.req_res_info))
            return posted

    def post_heatmap_data_to_api(self, payloads, debug=False):
        posted = False
        if len(payloads) == 0: return posted

        try:
            self.req_res_info['request'] += 1
            heatmap_payload = []

            h_p = self.prepare_heatmap_payload()
            heatmap_payload = h_p

            if len(heatmap_payload) > 0:
                response = API_Utils.data_poster_api_heatmap(heatmap_payload)
   
            if debug:
                print("PAYLOAD", heatmap_payload)
                print("RESPONSE", response.text)

            posted = True if response.status_code == requests.codes.ok else False
            self.req_res_info['successful'] += 1

        except ReadTimeout as e:        
            self.req_res_info['read_timeout'] += 1
        except ConnectionError as e:    
            self.req_res_info['connection_error'] += 1
        except Exception as e:          
            print("e",e)
            self.req_res_info['exception'] += 1
        finally:
            if debug: 
                print("post_heatmap_data_to_api:    {}\nreq_res_info:        {}\n".format(posted, self.req_res_info))
            return posted

    def post_dwelltime_data_to_api(self, payloads, debug=False):
        posted = False
        if len(payloads) == 0: return posted

        try:
            self.req_res_info['request'] += 1
            dwelltime_payload = []

            dt_p = self.prepare_dwelltime_payload(payloads)
            if len(dt_p) > 0:
                for p in dt_p:
                    dwelltime_payload = p

                    if len(dwelltime_payload) > 0:
                        response = API_Utils.data_poster_api_dwell(dwelltime_payload)
        
                    if debug:
                        print("PAYLOAD", dwelltime_payload)
                        print("RESPONSE", response.text)

                    posted = True if response.status_code == requests.codes.ok else False
                    self.req_res_info['successful'] += 1

        except ReadTimeout as e:        
            self.req_res_info['read_timeout'] += 1
        except ConnectionError as e:    
            self.req_res_info['connection_error'] += 1
        except Exception as e:          
            print("e",e)
            self.req_res_info['exception'] += 1
        finally:
            if debug: 
                print("post_dwelltime_data_to_api:    {}\nreq_res_info:        {}\n".format(posted, self.req_res_info))
            return posted
        
    def post_dwelltime_slots_data_to_api(self, payloads, debug=False):
        posted = False
        if len(payloads) == 0: return posted

        try:
            self.req_res_info['request'] += 1
            dwelltime_payload = []

            dt_p = self.prepare_dwelltime_raw_data_payload(payloads)
            if len(dt_p) > 0:
                response = API_Utils.data_poster_api_dwell_slots_data(dt_p)
        
            if debug:
                print("PAYLOAD", dwelltime_payload)
                print("RESPONSE", response.text)

            posted = True if response.status_code == requests.codes.ok else False
            self.req_res_info['successful'] += 1

        except ReadTimeout as e:        
            self.req_res_info['read_timeout'] += 1
        except ConnectionError as e:    
            self.req_res_info['connection_error'] += 1
        except Exception as e:          
            print("e",e)
            self.req_res_info['exception'] += 1
        finally:
            if debug: 
                print("post_dwelltime_raw_data_to_api:    {}\nreq_res_info:        {}\n".format(posted, self.req_res_info))
            return posted

    def prepare_dwelltime_payload(self, dwelltime_records):
        dwelltime_payload = []

        detail = []
        for record in dwelltime_records:
            footfall = record.get('footfall')
            dt = record.get('dt')
            GD = record.get('GD')
            h = record.get('h')

            sid = record.get('sid')
            fid = record.get('fid')
            cid = record.get('cid')
            sec = record.get('sec')

            T = record.get('T')
            T = T + "T00:00:00.000Z"

            detail.append({"h": h, "footfall": footfall, "dt": dt})
            final_data = {"sid": sid, "fid": fid, "cid": cid, "sec": sec, "GD": GD, "T": T, "detail": detail}

            dwelltime_payload.append(final_data)

        return dwelltime_payload
    
    # Method for preparing raw dwelltime payload for slots API
    def prepare_dwelltime_raw_data_payload(self, dwelltime_records):
        dwelltime_payload = []

        for record in dwelltime_records:
            print("Record: ", record)
            sid = record.get('sid')
            fid = record.get('fid')
            cid = record.get('cid')
            sec = record.get('sec')
            dt = record.get('dt')

            T = record.get('T')
            T = T.replace(' ', 'T') + 'Z'

            tid = record.get('id')

            final_data = {"sid": sid, "fid": fid, "cid": cid, "sec": sec, "dt": dt, "T": T, "tid": tid}

            dwelltime_payload.append(final_data)

        return dwelltime_payload
    
    def convert_heatmap_payload_object_to_list(self, records): # parses heatmap's string values and converts them to list
        for record in records:
            record.update({'det':literal_eval(record.get('det'))})
        return records

    def prepare_heatmap_payload(self):
        heatmap_payload = []

        heatmap_records = self.read_heatmap_data(self.con, 'heatmap_data', self.max_records, debug=False)

        det = []
        for record in heatmap_records:
            x = int(record.get('x'))
            y = int(record.get('y'))
            g = -1
            v = record.get('v')

            sid = record.get('sid')
            fid = record.get('fid')
            cid = record.get('cid')

            T = record.get('T')
            T = T.split(" ")[0]
            T = T + "T00:00:00.000Z"

            det.append([x, y, g, v])
            final_data = {"sid": sid, "fid": fid, "cid": cid, "T": T, "det": det}
        
        heatmap_payload.append(final_data)

        return heatmap_payload

    def start_poster(self, table_name, check_internet_after=30, index = 0, debug=False):
        starting_time_heatmap = time.time()
        starting_time_dwell = time.time()
        delay_heatmap = hlp.read_poster_timedelay_value('heatmap_delay')
        delay_dwell = hlp.read_poster_timedelay_value('dwelltime_delay')

        while True:
            time.sleep(1)
            index = 0 if index == 1000 else index + 1
            if index % check_internet_after == 0 and not is_internet_available(debug=debug): continue
            if not is_sqlite_connected(self.con): self.con = self.get_local_db_con()

            # Posting footfall data
            records = self.read_footfall_data(self.con, 'data', self.max_records, debug=debug)

            eval_records = records

            if records is not False and self.post_footfall_data_to_api(eval_records, debug=debug): 
                keys, values = DataPoster.get_keys_values(records)
                while not self.delete_data(self.con, 'data', keys, values, debug=debug): pass    
                if debug: print("\nIndex: ", index)
            
            now_heatmap = time.time()
            elpased_time_heatmap = math.trunc(now_heatmap) - math.trunc(starting_time_heatmap)
            #print("HEATMAP!!!: ",elpased_time_heatmap)
            #if int(math.trunc(elpased_time_heatmap)) == delay_heatmap:
            if int(math.trunc(elpased_time_heatmap)) in range(delay_heatmap - 10, delay_heatmap + 10):
                print("HEATMAP POSTER!!!")
                h_r = self.read_limited_data(self.con, 'heatmap_data', 'heatmap', self.max_records, debug=debug)
                delay_heatmap = hlp.read_poster_timedelay_value('heatmap_delay')
                starting_time_heatmap = time.time()
                # print(self.post_heatmap_data_to_api(h_r, debug=debug))
                # if is_api_available(debug=debug) == True:
                #print("H_R: ", h_r)
                if len(h_r) > 0:
                    if hlp.is_internet_available():
                        if self.post_heatmap_data_to_api(h_r, debug=debug):
                            print("POSTING HEATMAP DATA")
                            keys, values = DataPoster.get_keys_values(h_r)
                            while not self.delete_data(self.con, 'heatmap_data', keys, values, debug=debug): pass    
                            if debug: print("\nIndex: ", index)
                        
                    else:
                        count = 5
                        while count > 1:
                            print("Re_trying HEATMAP!!!")
                            # if is_api_available(debug=debug) == True:    
                            if self.post_heatmap_data_to_api(h_r, debug=debug):
                                keys, values = DataPoster.get_keys_values(h_r)
                                while not self.delete_data(self.con, 'heatmap_data', keys, values, debug=debug): pass    
                                if debug: print("\nIndex: ", index)
                            count = count -1
                            time.sleep(10)
                        delay_heatmap = hlp.read_poster_timedelay_value('heatmap_delay')
                        starting_time_heatmap = time.time()
                        starting_time_dwell = time.time()
                else:
                    print("NO HEATMAP DATA TO SEND")

            dt_records = self.read_dwelltime_data(self.con, 'data', self.max_records, debug=debug)
            # print("DT_R: ", dt_r)
            
            #eval_records = self.convert_heatmap_payload_object_to_list(records)

            dt_raw_records = self.read_dwelltime_raw_data(self.con, 'data', self.max_records, debug=debug)
            
            now_dwell = time.time()   
            elpased_time_dwell = math.trunc(now_dwell) - math.trunc(starting_time_dwell)
            #print("DWELLTIME!!!: ", elpased_time_dwell)
            #if int(math.trunc(elpased_time_dwell)) == delay_dwell:
            if int(math.trunc(elpased_time_dwell)) in range(delay_dwell - 5, delay_dwell + 5):
                print("DWELL TIME POSTER!!!")
                dt_r = self.read_limited_data(self.con, 'data', 'dwelltime', self.max_records, debug=debug)
                delay_dwell = hlp.read_poster_timedelay_value('dwelltime_delay')
                starting_time_dwell = time.time()

                #print("DT_R: ", dt_r)
                if len(dt_r) > 0:
                    if hlp.is_internet_available():
                        if self.post_dwelltime_data_to_api(dt_records, debug=debug):
                            if self.post_dwelltime_slots_data_to_api(dt_raw_records, debug=debug):
                                print("POSTING DWELLTIME DATA") 
                                keys, values = DataPoster.get_keys_values(dt_r)
                                while not self.delete_data(self.con, 'data', keys, values, debug=debug): pass    
                                if debug: print("\nIndex: ", index)
                        
                    else:
                        count = 5
                        while count > 1:
                            print("Re_Trying DWELLTIME!!!")
                            # if is_api_available(debug=debug) == True:    
                            if self.post_dwelltime_data_to_api(dt_records, debug=debug):
                                if self.post_dwelltime_slots_data_to_api(dt_raw_records, debug=debug): 
                                    keys, values = DataPoster.get_keys_values(dt_r)
                                    while not self.delete_data(self.con, 'data', keys, values, debug=debug): pass    
                                    if debug: print("\nIndex: ", index)
                            count = count -1
                            time.sleep(10)
                        delay_dwell = hlp.read_poster_timedelay_value('dwelltime_delay')
                        starting_time_dwell = time.time()
                else:
                    print("NO DWELLTIME DATA TO SEND")


    def generate_fake_data(self, table_name, record_count):
        con = self.get_local_db_conn()
        keys = ['id', 'cid', 'A', 'T', 'GD', 'MK', 'fid', 'EN', 'sid', 'EMP']
        for i in range(0, record_count):
            time = str(datetime.datetime.now()).replace(' ', 'T') + 'Z';
            values = [str(i), "'61fbbe89c4ac84a0235e03db'", 1, "'"+str(time)+"'", 1, 0, "'61fbbe6ac4ac84a0235e0332'", 1, "'61fbbe4cc4ac84a0235e02e3'", 0]
            self.write_fake_data(con, table_name, keys, values)
        con.close()
    @staticmethod
    def get_keys_values(records):
        values  = []
        for rec in records: values.append((rec['id'], "'" + rec['T'] + "'"))
        return ['id', 'T'], values
    @staticmethod
    def _dict_factory(cursor, row):
        d = {}
        for idx, col in enumerate(cursor.description): d[col[0]] = row[idx]
        return d

    @staticmethod
    def main(data_poster_status):
        data_poster = DataPoster('Adlytic_Stats.db')
        #data_poster.generate_fake_data('data', 10000)
        prod = False
        debug = True
        while True:
            try:
                # raise ValueError('Testing multiprocessing shared memory from data_poster.py')
                data_poster.start_poster(table_name='data', debug=debug)
            except:
                error = traceback.format_exc()
                data_poster_status.value = error
                if prod:
                    print('Interrupted')
                    data_poster.close_local_db_con(debug=debug)
                else:
                    try: sys.exit(0)
                    except SystemExit: os._exit(0)

if __name__  == "__main__":

    DataPoster.main()
