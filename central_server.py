from quart import  request ,Quart, Response , websocket ,send_file, after_this_request
# Импортируем quart и зависимости
import subprocess
import coordinates_pb2 as c_pb2 # импорт сообщения - поправки координат
import  satellites_pb2 as s_pb2 # импорт сообщения - списка используемых спутников
from urllib.parse import urljoin
import math
import httpx
import asyncio
import sys
import user_class
import logging
import os
import dotenv as de

# === Константы ===
# Глобальные переменные
a = 6378137.0
b = 6356752.314
alpha = 1/298.3
PI = math.pi
e = math.sqrt((a**2 - b**2) / a**2)          
c = 299792458
W3 = 7.292115e-5
mu = 3.986004418e14
c20 = -1082.63e-6
R3 = 6378137.0
f = 1602 * 10 ** 6
dT = 0.0  
'''____________________________________________________________________________________________________________________'''
def BLH_to_ECEF(h, B, L):
    global a, b, e
    h = float(h)
    B = math.radians(float(B))
    L = math.radians(float(L))
    N = a * (1 - e ** 2 * math.sin(B)**2) ** -0.5
    x = (N + h) * math.cos(B) * math.cos(L)
    y = (N + h) * math.cos(B) * math.sin(L)
    z = (N * (1 - e**2) + h) * math.sin(B)
    return x, y, z
'''____________________________________________________________________________________________________________________'''
def ECEF_to_BLH(x, y, z):
    global a, b, e
    e2 = e**2
    p = math.hypot(x, y)
    L = math.atan2(y, x)
    if p < 1e-9 and abs(z) < 1e-9:
        return 0.0, 0.0, -a
    if p < 1e-9:
        B = PI/2 if z >= 0 else -PI/2
        h = abs(z) - b
        return math.degrees(B), math.degrees(L), h
    B = math.atan2(z, p * (1 - e2))
    for _ in range(20):
        sinB = math.sin(B)
        N = a / math.sqrt(1 - e2 * sinB * sinB)
        h = p / math.cos(B) - N
        denom = 1 - e2 * N / (N + h)
        if abs(denom) < 1e-12:
            break
        B_new = math.atan2(z, p * denom)
        if abs(B_new - B) < 1e-12:
            B = B_new
            break
        B = B_new
    sinB = math.sin(B)
    N = a / math.sqrt(1 - e2 * sinB * sinB)
    h = p / math.cos(B) - N
    return math.degrees(B), math.degrees(L), h
'''____________________________________________________________________________________________________________________'''



# общий лог сервера (Quart, Hypercorn, ошибки)
logging.basicConfig(
    filename="central_server.log",
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
    force=True,
)

# приглушаем  библиотеки
# logging.getLogger("httpx").setLevel(logging.WARNING)

# чистый лог данных пользователя
log = logging.getLogger("server")
log.setLevel(logging.INFO)
log.propagate = False # не дублировать в central_server.log

handler = logging.FileHandler("user_data.log", encoding="utf-8")
handler.setFormatter(logging.Formatter("%(asctime)s | %(message)s"))
log.addHandler(handler)

users = {}   # ip -> User

# реализация многопользовательского режима
def get_user(ip):
    """Возвращает существующего пользователя или создаёт нового."""
    if ip not in users:
        users[ip] = user_class.User(ip=ip)
    return users[ip]

def find_user(ip):
    """Возвращает пользователя по ip или None, если он ещё не зарегистрирован."""
    return users.get(ip)
# пользователь создается при передаче списка номеров спутников
# в ручке correction проверяется его наличие


lst_salellites = [] # список спутников используемых потребителем

# Порты и координаты соответствуют станциям, запускаемым из script.ps1.
# ionix_application.py на порту 5003 — отдельный TCP-сервис и в коррекции
# базовых станций не участвует.

envs = de.dotenv_values(".env")

# lst_bs = [
#     {
#         'station': 1,  # ServerNew.py, порт 5001
#         'port':  int(envs['port1']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 2,  # ServerNew2.py, порт 5002
#         'port': int(envs['port2']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 3,  # ServerNew3.py, порт 5005
#         'port': int(envs['port3']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 4,  # ServerNew4.py, порт 5006
#         'port': int(envs['port4']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 5,  # ServerNew5.py, порт 5007
#         'port': int(envs['port5']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 6,  # ServerNew6.py, порт 5008
#         'port': int(envs['port6']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 7,  # ServerNew7.py, порт 5009
#         'port': int(envs['port7']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 8,  # ServerNew8.py, порт 5010
#         'port': int(envs['port8']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 9,  # ServerNew9.py, порт 5011
#         'port': int(envs['port9']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 10,  # ServerNew10.py, порт 5012
#         'port': int(envs['port10']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 11,  # ServerNew10.py, порт 5012
#         'port': int(envs['port11']),
#         'x': None, 'y': None, 'z': None,
#     },
#     {
#         'station': 12,  # ServerNew10.py, порт 5012
#         'port': int(envs['port12']),
#         'x': None, 'y': None, 'z': None,
#     },



# ]

# station_coordinates = [
#     # (143.5916614, 55.7616721, 37.6181044),  # 5001
#     # (150.9000842, 55.7529465, 37.5937655),  # 5002
#     # (129.3687761, 55.7387651, 37.6030014),  # 5005 (расчетная позиция центрального узла)
#     # (140.7513406, 55.7406747, 37.6493542),  # 5006
#     # (137.9323440, 55.7545729, 37.6655252),  # 5007
#     # (131.1771025, 55.7502329, 37.6381825),  # 5008
#     # (160.4837007, 55.7592682, 37.6309580),  # 5009
#     # (145.0004754, 55.7472833, 37.5965972),  # 5010
#     # (167.2226010, 55.7612008, 37.6321107),  # 5011
#     # (152.9761125, 55.7595621, 37.6269682),  # 5012

#     ( float(envs.get('h1')), float(envs.get('B1')), float(envs.get('L1')) ), # 5001
#     ( float(envs.get('h2')), float(envs.get('B2')), float(envs.get('L2')) ), # 5002
#     ( float(envs.get('h3')), float(envs.get('B3')), float(envs.get('L3')) ), # 5005
#     ( float(envs.get('h4')), float(envs.get('B4')), float(envs.get('L4')) ), # 5006
#     ( float(envs.get('h5')), float(envs.get('B5')), float(envs.get('L5')) ), # 5007
#     ( float(envs.get('h6')), float(envs.get('B6')), float(envs.get('L6')) ), # 5008
#     ( float(envs.get('h7')), float(envs.get('B7')), float(envs.get('L7')) ), # 5009
#     ( float(envs.get('h8')), float(envs.get('B8')), float(envs.get('L8')) ), # 5010
#     ( float(envs.get('h9')), float(envs.get('B9')), float(envs.get('L9')) ), # 5011
#     ( float(envs.get('h10')), float(envs.get('B10')), float(envs.get('L10')) ), # 5012
#     ( float(envs.get('h11')), float(envs.get('B11')), float(envs.get('L11')) ), # 5013
#     ( float(envs.get('h12')), float(envs.get('B12')), float(envs.get('L12')) ), # 5014

# ]
# for station, coordinates in zip(lst_bs, station_coordinates):
#     station['x'], station['y'], station['z'] = BLH_to_ECEF(*coordinates)


active_stations = [1, 3, 4]  # номера включённых станций

lst_bs = [
    {
        'station': n,
        'port': int(envs[f'port{n}']),
        'x': None, 'y': None, 'z': None,
    }
    for n in active_stations
]

station_coordinates = [
    (
        float(envs[f'h{n}']),
        float(envs[f'B{n}']),
        float(envs[f'L{n}']),
    )
    for n in active_stations
]

for station, coordinates in zip(lst_bs, station_coordinates):
    station['x'], station['y'], station['z'] = BLH_to_ECEF(*coordinates)


app = Quart(__name__)

@app.route('/')
async def hello_world():
    return 'Hello, World!'


@app.route('/correction', methods=['POST'])
async def correction():
    binary_data = await request.get_data()

    user = find_user(request.remote_addr)
    if user is None:
        return Response("User not registered. Send /satellites first.",
                        status=403, mimetype='text/plain')
    
    if binary_data == b'delete':
        users.pop(request.remote_addr, None)
        return Response(b"OK", status=200)

    # в quart нет request.data есть request.body
    coords = c_pb2.Coordinates()
    coords.ParseFromString(binary_data)

    # сырые координаты вычисленные по спутникам
    user.x, user.y, user.z = coords.x, coords.y, coords.z
    # геодезически точные координаты
    x_pr, y_pr, z_pr = coords.x_pr, coords.y_pr, coords.z_pr

            
    sw = sx = sy = sz = 0.0   

    satellites_msg = s_pb2.SatelliteList(names=user.satellite_lst)

    async with httpx.AsyncClient(timeout=10) as client:
        tasks = []
        for station in lst_bs:
            tasks.append(
                client.post(
                    f"http://127.0.0.1:{station['port']}/correct",
                    content=satellites_msg.SerializeToString(),
                    headers={
                        "Content-Type": "application/x-protobuf",
                        "Accept": "application/x-protobuf",
                    },
                )
            )

        responses = await asyncio.gather(*tasks)   # ждём один раз, получаем список ответов

    for station, response in zip(lst_bs, responses):
        response.raise_for_status()
        print(response.status_code)
        correction = c_pb2.Coordinates()
        correction.ParseFromString(response.content)
        dx, dy, dz = correction.x, correction.y, correction.z

        distance = math.sqrt((user.x - station['x'])**2 +
                             (user.y - station['y'])**2 +
                             (user.z - station['z'])**2)
        W = 1 / max(distance**2, 1e-12)
        sw += W
        sx += W * dx
        sy += W * dy
        sz += W * dz

        user.dx, user.dy, user.dz = sx / sw, sy / sw, sz / sw   # сохраняем поправку в пользователе

    coords = c_pb2.Coordinates(x=user.dx, y=user.dy, z=user.dz)
    binary_data = coords.SerializeToString()

    log.info(f"{request.remote_addr} | {user.x} | {user.y} |\
        {user.z} | {x_pr} | {y_pr} | {z_pr} | {user.dx} | {user.dy} | {user.dz}")
    
    return Response(binary_data, mimetype='application/x-protobuf')


# ручка коррекции с использованием web socket
@app.websocket('/ws')
async def correction_ws():
    try:
        while True:
            binary_data = await websocket.receive()
            coords = c_pb2.Coordinates()
            coords.ParseFromString(binary_data)
                
            user = find_user(websocket.remote_addr)
            if user is None:
                await websocket.send("User not registered. Send /satellites first.")
                return
            # сырые координаты вычисленные по спутникам
            user.x, user.y, user.z = coords.x, coords.y, coords.z
            # геодезически точные координаты
            x_pr, y_pr, z_pr = coords.x_pr, coords.y_pr, coords.z_pr

            sw = sx = sy = sz = 0.0   

            satellites_msg = s_pb2.SatelliteList(names=user.satellite_lst)
            
            async with httpx.AsyncClient(timeout=10) as client:
                tasks = []
                for station in lst_bs:
                    tasks.append(
                        client.post(
                        f"http://127.0.0.1:{station['port']}/correct",
                            content=satellites_msg.SerializeToString(),
                            headers={
                                "Content-Type": "application/x-protobuf",
                                "Accept": "application/x-protobuf",
                            },
                        )
                    )

                responses = await asyncio.gather(*tasks)   # ждём один раз, получаем список ответов

            for station, response in zip(lst_bs, responses):
                response.raise_for_status()
                print(response.status_code)
                correction = c_pb2.Coordinates()
                correction.ParseFromString(response.content)
                dx, dy, dz = correction.x, correction.y, correction.z

                distance = math.sqrt((user.x - station['x'])**2 +
                                     (user.y - station['y'])**2 +
                                     (user.z - station['z'])**2)
                W = 1 / max(distance**2, 1e-12)
                sw += W
                sx += W * dx
                sy += W * dy
                sz += W * dz

                user.dx, user.dy, user.dz = sx / sw, sy / sw, sz / sw   # сохраняем поправку в пользователе

                user.ip =  websocket.remote_addr



            coords = c_pb2.Coordinates(x=user.dx, y=user.dy, z=user.dz)
            await websocket.send(coords.SerializeToString())

            log.info(f"{websocket.remote_addr} | {user.x} | {user.y} |\
                        {user.z} | {x_pr} | {y_pr} | {z_pr} | {user.dx} | {user.dy} | {user.dz}")

    except Exception as e:
            print(f"Соединение закрыто или ошибка: {e}")

            try:
                users.pop(user.ip, None)
            except Exception as e:
                print(f"не получилось удалить пользователя {e}")


@app.route('/satellites', methods=['POST'])
async def get_satellites():
    sats = s_pb2.SatelliteList()
    sats.ParseFromString(await request.get_data())

    user = get_user(request.remote_addr)
    user.satellite_lst = list(sats.names)

    satellite_data = sats.SerializeToString()
    
    async with httpx.AsyncClient(timeout=10) as client:
        await asyncio.gather(*[
            client.post(
                f"http://127.0.0.1:{station['port']}/satellites",
                content=satellite_data,
                headers={"Content-Type": "application/x-protobuf"},
            )
            for station in lst_bs
        ])

    return Response(b"OK", status=200, mimetype='text/plain')

from shapely.geometry import Point, Polygon
import simplekml
import os
import tempfile


@app.route('/map', methods=['GET'])
async def get_map():
# координаты границ  Москвы
    area_coords = [
        (36.803, 55.143),
        (36.950, 55.235),
        (37.115, 55.375),
        (37.180, 55.515),
        (37.220, 55.690),
        (37.345, 55.835),
        (37.495, 55.965),
        (37.720, 56.020),
        (37.955, 56.035),
        (38.190, 56.010),
        (38.345, 55.930),
        (38.440, 55.790),
        (38.505, 55.610),
        (38.465, 55.430),
        (38.365, 55.285),
        (38.190, 55.205),
        (37.965, 55.165),
        (37.720, 55.145),
        (37.470, 55.135),
        (37.245, 55.140),
        (37.030, 55.150),
        (36.803, 55.143),  # замыкание
    ]




    # координаты границ карты
    # area_coords = [
    # (37.6217935, 55.7560673),  #  Нижний левый 
    # (37.6229820, 55.7560760),  #  Нижний правый 
    # (37.6228520, 55.7564461),  #  Верхний правый 
    # (37.6220052, 55.7563551),  #  Верхний левый 
    # (37.6217935, 55.7560673),  # Замыкающая точка - возврат в  Нижний левый угол
    # ]

    user = request.remote_addr

    polygon = Polygon(area_coords)

    min_lon, min_lat, max_lon, max_lat = polygon.bounds

    # user = '127.0.0.1'
    precission_coords = []
    raw_coords = []

    with open('user_data.log','r',encoding='UTF-8') as f:
        loglines = f.readlines()
        for line in loglines:
            line = line.strip().split('|')
            if line[1].strip() == user:
                # точные координаты
                B, L, H  = ECEF_to_BLH(float(line[5]),
                                        float(line[6]),
                                        float(line[7])
                )
                if polygon.contains(Point(L,B)):
                    precission_coords.append((L, B))

                # сырые координаты
                B, L, H  = ECEF_to_BLH(float(line[2]),
                                        float(line[3]),
                                        float(line[4])
                )
                if polygon.contains(Point(L, B)):
                    raw_coords.append((L, B))
        # log.info(f"{request.remote_addr} | {user.x} | {user.y} |\
        # {user.z} | {x_pr} | {y_pr} | {z_pr} | {user.dx} | {user.dy} | {user.dz}")

    # Сохранение в KML для Google Earth (включая сам контур участка)
    kml = simplekml.Kml()

    #  Стиль для точных координат 
    style_pr = simplekml.Style()
    style_pr.iconstyle.icon.href = 'http://google.com'
    style_pr.iconstyle.color = simplekml.Color.green  # Цвет иконки
    style_pr.iconstyle.scale = 0.3                  # Размер иконки (1.0 - стандарт)
    style_pr.labelstyle.scale = 0.5                   # Размер шрифта подписи
    style_pr.labelstyle.color = simplekml.Color.lightgreen

    #  Стиль для сырых координат 
    style_raw = simplekml.Style()
    style_raw.iconstyle.icon.href = 'http://google.com'
    style_raw.iconstyle.color = simplekml.Color.red
    style_raw.iconstyle.scale = 0.3
    style_raw.labelstyle.scale = 0.5
    style_raw.labelstyle.color = simplekml.Color.white



    # добавление участка
    pol = kml.newpolygon(name="Границы участка", outerboundaryis=area_coords)
    pol.style.polystyle.color = simplekml.Color.changealphaint(50, simplekml.Color.green)   


# Добавляем сгенерированные метки
    # точные координаты
    for idx, (lon, lat) in enumerate(precission_coords, start=1):
        pnt = kml.newpoint(name=f"pr_{idx}", coords=[(lon, lat)])
        pnt.description = f"Широта: {lat:.6f}, Долгота: {lon:.6f}"
        pnt.style = style_pr

    # сырые координаты
    for idx, (lon, lat) in enumerate(raw_coords, start=1):
        pnt = kml.newpoint(name=f"raw_{idx}", coords=[(lon, lat)])
        pnt.description = f"Широта: {lat:.6f}, Долгота: {lon:.6f}"
        pnt.style = style_raw

# Добавляем треки
    # Линия для точных координат (зеленая)
    line_pr = kml.newlinestring(name="Трек pr", coords=precission_coords)
    line_pr.style.linestyle.color = simplekml.Color.green
    line_pr.style.linestyle.width = 3  # Толщина линии в пикселях

    # Линия для сырых координат (красная)
    line_raw = kml.newlinestring(name="Трек raw", coords=raw_coords)
    line_raw.style.linestyle.color = simplekml.Color.red
    line_raw.style.linestyle.width = 2


    # kml_text = kml.kml()
    # print("Количество Placemark:", kml_text.count("<Placemark"))
    # print("Есть pr_1:", "pr_1" in kml_text)
    # print("Есть raw_1:", "raw_1" in kml_text)



    kml.save(f"{user}_trac.kml")
    print("Точных координат:", len(precission_coords))
    print("Сырых координат:", len(raw_coords))

    # Создаём временный файл с расширением .kml
    fd, temp_path = tempfile.mkstemp(suffix=".kml")
    os.close(fd)  # Закрываем дескриптор, чтобы simplekml мог записать файл
    kml.save(temp_path)

    kml_text = kml.kml()

    # отправляем клиенту kml - файл
    # return await send_file(
    #     temp_path,
    #     mimetype="application/vnd.google-earth.kml+xml",
    #     as_attachment=True,
    #     attachment_filename=f"{user}_trac.kml",
    # )

    @after_this_request
    async def remove_temp_file(response):
        try:
            os.remove(temp_path)
        except OSError as e:
            print(f"Не удалось удалить временный файл: {e}")

        return response

    return await send_file(
        temp_path,
        mimetype="application/vnd.google-earth.kml+xml",
        as_attachment=True,
        attachment_filename="my_map.kml"
    )



if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5000, debug=True,  use_reloader=False)
