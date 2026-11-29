import sys
import asyncio
from quart import Quart, request, Response
import coordinates_pb2 as c_pb2
import satellites_pb2 as s_pb2
import user_class
import math
import os
import dotenv as de

envs = de.dotenv_values(".env")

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


X_geodez , Y_geodez, Z_geodez = BLH_to_ECEF( float(envs.get('h12')), float(envs.get('B12')), float(envs.get('L12')) )

app = Quart(__name__)
lst_satellites = []

@app.route('/correct', methods=['POST'])
async def get_xyz():

    sats = s_pb2.SatelliteList()
    sats.ParseFromString(await request.get_data())

    # координаты базовой станции
    station_X, station_Y, station_Z = BLH_to_ECEF( float(envs.get('h12')), float(envs.get('B12')), float(envs.get('L12')) )
    # coords = c_pb2.Coordinates()
    # coords.ParseFromString(await request.get_data())

    proc = await asyncio.create_subprocess_exec(
        sys.executable, 'base_station.py',
        str(station_X), str(station_Y), str(station_Z), ",".join(sats.names),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate()

    if proc.returncode != 0:
        return Response(err, status=500, mimetype='text/plain')

    line = out.decode().strip()
    if not line:
        return Response("Base station returned no correction",
                        status=500, mimetype='text/plain')

    dX, dY, dZ = map(float, line.split())
    delta = c_pb2.Coordinates(x=dX, y=dY, z=dZ)
    return Response(delta.SerializeToString(),
                    mimetype='application/x-protobuf')
# конец функции коррекции

@app.route('/satellites', methods=['POST'])
async def get_satellites():
    global lst_satellites
    sats = s_pb2.SatelliteList()
    sats.ParseFromString(await request.get_data())
    lst_satellites = list(sats.names)
    return Response(b"OK", status=200, mimetype='text/plain')

if __name__ == '__main__':
    
    app.run(host="127.0.0.1", port=int(envs['port12']), debug=True)
