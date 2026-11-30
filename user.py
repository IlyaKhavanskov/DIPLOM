import coordinates_pb2 as c_pb2
import satellites_pb2 as s_pb2
import user_class
import requests as rq
import lib as fn # подгрузка используемыз библиотек
import parsing_SATELLITES_COORDS as pi # парсер координат спутников
import numpy as np
import math
import initial_satellite as ins
import parse_rinex as pr
import parser_sp3_fixed as pf
import redis.asyncio as aioredis 
import asyncio

async def get_sats():
    async with aioredis.Redis(host='localhost', port=6379, db=0, decode_responses=True) as r:
        keys = await r.keys('R*')                      # ключи = PRN спутников
        hashes = await asyncio.gather(*(r.hgetall(k) for k in keys))

    sats = []
    for h in hashes:
        if not h:
            continue
        sat = {}
        for k, v in h.items():
            try:
                sat[k] = float(v)
            except ValueError:
                sat[k] = v
        sats.append(sat)

    if not sats:
        raise RuntimeError('Redis пуст: сначала запусти initial_satellite.py')
    return sats


def move_consumer(x_start,y_start, z_start, x_final, y_final, z_final,satellites_coords, session, url,steps=10):
    # шаг по координатам
    delta_x  = (x_final - x_start)/ steps
    delta_y  = (y_final - y_start)/ steps
    delta_z  = (z_final - z_start)/ steps

    for i in range(steps):
    # шаг по координатам
        x_start += delta_x
        y_start += delta_y
        z_start += delta_z

    # геодезические координаты


        #  считаем координаты по спутникам
        x_raw, y_raw, z_raw ,dt = fn.location((x_start,y_start,z_start), satellites_coords)

        msg = c_pb2.Coordinates( x_pr=x_start,  y_pr=y_start,  z_pr=z_start,x= x_raw,y=y_raw,z=z_raw)

        
        response = session.post(
                URL,
                data=msg.SerializeToString(),
                headers={
                    "Content-Type": "application/x-protobuf",
                    "Accept": "application/x-protobuf",
                },
                timeout=10,
        )

        print("Статус-код:", response.status_code)

        response.raise_for_status()

        result = c_pb2.Coordinates()
        result.ParseFromString(response.content)

        print(f"x={result.x}, y={result.y}, z={result.z}")
    
    
    
    

if __name__ == '__main__':

    # начальное положение потребителя
    

    X_, Y_,  Z_ = fn.BLH_to_ECEF(150.1283435, 55.7558120, 37.6203368 )

    # промежуточное положение
    X_1, Y_1,  Z_1 = fn.BLH_to_ECEF(148.2565315, 55.7568217, 37.6221491 )

    # конечное положение
    X_f, Y_f,  Z_f = fn.BLH_to_ECEF(148.9512347, 55.7555592, 37.6244812 )

    delta_x = 3
    delta_y = 3
    delta_z = 0

    URL = "http://127.0.0.1:5000/correction"



    filename ='BRD400DLR_S_20260010000_01D_MN.rnx.gz'

    # старая версия определения координат спутников
    # satellites = pi.parse_rinex(filename)

    # новое определение координат спутников\
    #  потом убрать т брать спутники из redis
    # sp3 = pf.parser_sp3('COD0OPSRAP_20263060000_01D_05M_ORB.SP3.gz')
    # rinex = pr.parse_rinex('AGA100RUS_R_20263062115_01D_RN.rnx.gz')
    # satellites = ins.find_satellite(sp3,rinex, epochs='2026-11-02 21:45:00.000')

    # print(satellites)


    satellites =  asyncio.run(get_sats())

    # pi.plot_sat_coords( satellites,(X_,Y_,Z_) )

    # отбор спутников рядом с точкой на сфере орбиты
    # H_sat = 19100000 # радиус области отбора вокруг точки на сфере, м
    # H = fn.R3 + 19100000 # радиус орбиты ГЛОНАСС, м
    # B, L, h = fn.ECEF_to_BLH(X_, Y_, Z_)
    # x_sphere, y_sphere, z_sphere = fn.BLH_to_ECEF(H, B, L)

    lat, lon, h = fn.ECEF_to_BLH(X_, Y_, Z_)
    user_satellites = []
    for s in satellites:
        el, _ = fn.elev_az((X_, Y_, Z_), (s['x'], s['y'], s['z']), lat, lon)
        if el >= 10:
            user_satellites.append(s)

    

    # for satellite in satellites:
    #     if (satellite['x']- x_sphere )**2 + \
    #         (satellite['y']- y_sphere )**2 + \
    #         (satellite['z']- z_sphere )**2 < ( H_sat + 4000000)**2:

    #         user_satellites.append(satellite)
    #         print(satellite['R'])
                
                # r = (satellite['x']- x_sphere )**2 + \
                #     (satellite['y']- y_sphere )**2 + \
                #     (satellite['z']- z_sphere )**2

    satellites_coords=[]
    for satellite in user_satellites:

            satellites_coords.append([
                float(np.asarray(satellite['x']).ravel()[0]),
                float(np.asarray(satellite['y']).ravel()[0]),
                float(np.asarray(satellite['z']).ravel()[0])
            ])

    satellites_coords = np.array(satellites_coords, dtype=float)

    #  сообщение серверу о созвездии спутников
    sats = s_pb2.SatelliteList(names=[satellite['R'] for satellite in user_satellites])

    # создаем сессию
    session = rq.Session()
    # общий заголовок для сессии
    session.headers.update({
        "Content-Type": "application/x-protobuf",
        "Accept": "application/x-protobuf",
    })


    try:
        session.post("http://127.0.0.1:5000/satellites",
                data=sats.SerializeToString(),
                headers={"Content-Type": "application/x-protobuf"},
                timeout=10)
    except Exception:
        print('Ошибка, центральный сервер еще не поднят') 

    # for i in range(10):
    #     X_ += delta_x # геодезические координаты
    #     Y_ += delta_y
    #     Z_ += delta_z

    #     #  считаем координаты по спутникам
    #     x_raw, y_raw, z_raw ,dt = fn.location((X_,Y_,Z_), satellites_coords)

    #     msg = c_pb2.Coordinates( x_pr=X_,  y_pr=Y_,  z_pr=Z_,x= x_raw,y=y_raw,z=z_raw)

    #     try:
    #         response = session.post(
    #             URL,
    #             data=msg.SerializeToString(),
    #             headers={
    #                 "Content-Type": "application/x-protobuf",
    #                 "Accept": "application/x-protobuf",
    #             },
    #             timeout=10,
    #         )

    #         print("Статус-код:", response.status_code)

    #         response.raise_for_status()

    #         result = c_pb2.Coordinates()
    #         result.ParseFromString(response.content)

    #         print(f"x={result.x}, y={result.y}, z={result.z}")

    #     except rq.RequestException as e:
    #         print("Ошибка HTTP-запроса:", e)
    #     except Exception as e:
    #         print("Ошибка обработки ответа:", e)
    #     finally:
    #             # закрываем сессию
    #             session.close()


    move_consumer(
        X_, Y_, Z_,
        X_1, Y_1,  Z_1,
        satellites_coords, session, URL,
        steps=10,
    )



    move_consumer(
        X_1, Y_1,  Z_1,
        X_f, Y_f, Z_f,
        satellites_coords, session, URL,
        steps=10,
    )

        # закрываем сессию
    session.close()