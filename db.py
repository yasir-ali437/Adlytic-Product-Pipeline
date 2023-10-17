import sqlite3
from threading import Thread
from enums import COLOR as cl, MODULE as mod, GENERAL as gnrl, POSTER_IDS
from memory import Memory
import time
from json import dumps


class DB:
    conn    = None
    memory  = Memory.get_instance()
    @staticmethod
    def connect_to_db(name):
        if DB.conn == None:
            try:
                DB.conn = sqlite3.connect(name, check_same_thread=False, timeout=10)
                print(cl.OKGREEN + 'Success: Successfully opened database: ' + name + cl.ENDC)
            except:
                print(cl.FAIL + 'Error: Could not connect to db: ' + str(name) + cl.ENDC)
        else:
            print(cl.OKGREEN + 'Success: Already connected to database: ' + name + cl.ENDC)
        return DB.conn

    @staticmethod
    def init_db():
        conn = DB.conn
        cur = conn.cursor()
        sql_query = "CREATE TABLE IF NOT EXISTS data(id INT, cid TEXT, A INT, T TEXT, GD INT, MK INT, fid TEXT, EN INT, sid TEXT, EMP INT, I TEXT, det TEXT, Q TEXT, DIR INT, E INT, dt TEXT, SKILL TEXT, sec TEXT, TYPE VARCHAR(25));"
        result = cur.execute(sql_query)
        sql_query = "CREATE TABLE IF NOT EXISTS data_persistent(id INT, cid TEXT, A INT, T TEXT, GD INT, MK INT, fid TEXT, EN INT, sid TEXT, EMP INT, I TEXT, det TEXT, Q TEXT, DIR INT, E INT, dt TEXT, SKILL TEXT, sec TEXT, TYPE VARCHAR(25));"
        result = cur.execute(sql_query)

        sql_query = "CREATE TABLE IF NOT EXISTS heatmap_data(id INT, cid TEXT, fid TEXT, sid TEXT, T TEXT, x TEXT, y TEXT, xy TEXT, SKILL TEXT);"
        result = cur.execute(sql_query)
        sql_query = "CREATE TABLE IF NOT EXISTS heatmap_data_persistent(id INT, cid TEXT, fid TEXT, sid TEXT, T TEXT, x TEXT, y TEXT, xy TEXT, SKILL TEXT);"
        result = cur.execute(sql_query) 

        cur.close()
        print(cl.OKGREEN + "Database initialized" + cl.ENDC)
        return


    @staticmethod
    def write_thread(argv, callback=None):
        conn = argv[0]
        stream_id = argv[1]
        min_len = argv[2]
        sleep_time = argv[3]
        #max_batch_size = argv[4]
        max_batch_size = 1000
        data = DB.memory.get_stream_data(stream_id)
        if DB.conn is not None:
            while True:
                time.sleep(sleep_time)
                # print("Running DB cycle")
                try:
                    cur = DB.conn.cursor()
                    data = DB.memory.get_data()
                    data_queue = data[stream_id][gnrl.QUEUE]
                    
                    data_to_save = []
                    heatmap_data_to_save = []

                    if data_queue.empty():
                        continue
                    data_queue_size = data_queue.qsize()
                    #print(data_queue_size)
                    #print('Entries: ' + str(data[stream_id][gnrl.ENTRIES]) + '    Exits: ' + str(data[stream_id][gnrl.EXITS]))

                    #print('POLYGON_ENTRIES: ' + str(data[stream_id][gnrl.POLYGON_ENTRIES]) + '    POLYGON_EXITS: ' + str(data[stream_id][gnrl.POLYGON_EXITS]))
                    #print('MALE_COUNT: ' + str(data[stream_id][gnrl.MALE_COUNT]) + '    FEMALE_COUNT: ' + str(data[stream_id][gnrl.FEMALE_COUNT]))

                    if data_queue_size >= min_len:
                        temp_values = []
                        for _ in range(min(data_queue_size, max_batch_size)):
                            value = data_queue.get()
                            temp_values.append(value)
                            id  = str(value[gnrl.ID])
                            cid = str(value[POSTER_IDS.CID])
                            A   = str(value[gnrl.A])
                            T   = str(value[gnrl.T])
                            GD  = str(value[gnrl.GD])
                            MK  = str(value[gnrl.MK])
                            fid = str(value[POSTER_IDS.FID])
                            EN  = str(value[gnrl.EN])
                            sid = str(value[POSTER_IDS.SID])
                            EMP = str(value[gnrl.EMP])
                            I   = str(value[gnrl.I])

                            det = str(value[gnrl.det]) # old heatmap
                            #HM = str(value(gnrl.HM)) # new heatmap
                            #print("HM: ", HM)

                            Q    = str(value[gnrl.Q])
                            DIR  = str(value[gnrl.DIR])
                            E  = str(value[gnrl.E])
                            dt =  str(value[gnrl.dt])
                            SKILL = str(value[gnrl.SKILL])
                            sec = str(value[gnrl.sec])
                            # CT  = str(value[gnrl.COUNT_TYPE])
                            # data_to_save.append((id, cid, A, T, GD, MK, fid, EN, sid, EMP, CT))
                            #data_to_save.append((id, cid, A, T, GD, MK, fid, EN, sid, EMP, I, det, Q, DIR, E, dt, SKILL, sec))

                            if SKILL == "heatmap":
                                print("Writing data for track id: ", id)
                                x = str(value[gnrl.HEATMAP_X])
                                y = str(value[gnrl.HEATMAP_Y])
                                xy = str(value[gnrl.HEATMAP_XY])

                                heatmap_data_to_save.append((id, cid, fid, sid, T, x, y, xy, SKILL))

                            else:
                                data_to_save.append((id, cid, A, T, GD, MK, fid, EN, sid, EMP, I, det, Q, DIR, E, dt, SKILL, sec))

                        if len(heatmap_data_to_save) > 0:
                            cur.executemany("INSERT INTO heatmap_data(id, cid, fid, sid, T, x, y, xy, SKILL) VALUES (?,?,?,?,?,?,?,?,?);", heatmap_data_to_save)
                            cur.executemany("INSERT INTO heatmap_data_persistent(id, cid, fid, sid, T, x, y, xy, SKILL) VALUES (?,?,?,?,?,?,?,?,?);", heatmap_data_to_save)
                        
                        if len(data_to_save) > 0:
                            cur.executemany("INSERT INTO data(id, cid, A, T, GD, MK, fid, EN, sid, EMP, I, det, Q, DIR, E, dt, SKILL, sec) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);", data_to_save)
                            cur.executemany("INSERT INTO data_persistent(id, cid, A, T, GD, MK, fid, EN, sid, EMP, I, det, Q, DIR, E, dt, SKILL, sec) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);", data_to_save)

                        conn.commit()
                        cur.close()
                        if callback is not None:
                            callback()

                    print(cl.OKGREEN + 'Successfully data written to database' + cl.ENDC)
                except sqlite3.OperationalError as e:
                    print(cl.FAIL + 'Error Writing Database: ' + str(e) + cl.ENDC)
                    print(cl.FAIL + 'Putting values back in Memory' + cl.ENDC)
                    # Improve this piece of code
                    for temp_value in temp_values:
                        data_queue.put(temp_value)


    @staticmethod
    def write(argv, callback=None):
        print("argv", argv)
        thread = Thread(target=DB.write_thread, args=[argv, callback], daemon=True)
        thread.start()

