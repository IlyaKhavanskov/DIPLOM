import compareNew as cm
import parse_rinex as pr
import parser_sp3_fixed as pf

import asyncio
import redis.asyncio as aioredis  
import redis
from datetime import datetime

epochs = '''        2026-11-02 21:45:00.000
                    2026-11-02 19:45:00.000
                    2026-11-02 23:15:00.000
                    2026-11-02 23:45:00.000
                    2026-11-02 16:45:00.000
                    2026-11-02 19:15:00.000
                    2026-11-02 22:45:00.000
                    2026-11-02 18:15:00.000
                    2026-11-02 14:45:00.000
                    2026-11-02 16:15:00.000
                    2026-11-02 20:45:00.000
        '''

def find_satellite(sp3, rinex, epoch='2026-11-02 21:45:00.000'):

    glonass = []
    for sat_sp3 in sp3[epoch]:
        for sat_rinex in rinex[epoch]:
            if sat_sp3['R'].startswith('R') and sat_sp3['R'] == sat_rinex['R']:
                sat_rinex['x'] = sat_sp3['x']
                sat_rinex['y'] = sat_sp3['y']
                sat_rinex['z'] = sat_sp3['z']
                glonass.append(sat_rinex)

    glonass.sort(key=lambda x: x['R'])  # один раз после обоих циклов
    return glonass



async def main():

    rinex = pr.parse_rinex('AGA100RUS_R_20263062115_01D_RN.rnx.gz')
    sp3 = pf.parser_sp3('COD0OPSRAP_20263060000_01D_05M_ORB.SP3.gz')
    
    async with aioredis.Redis(host='localhost', port=6379, db=0, decode_responses=True) as r:
        # Очищаем базу перед записью, чтобы не было старых данных
        await r.flushdb()
        
        tasks = []
        # Перебираем эпохи
        for epoch_str in epochs.strip().splitlines():
            epoch = epoch_str.strip()
            
            # Пропускаем, если эпохи нет в файлах
            if epoch not in sp3 or epoch not in rinex:
                continue

            satellites = find_satellite(sp3, rinex, epoch=epoch)
            print(f"Эпоха {epoch}: {len(satellites)} спутников")

            
            dt = datetime.fromisoformat(epoch)
            tb = dt.hour * 3600 + dt.minute * 60

            # Формируем задачи для записи
            for sat in satellites:
                sat['tb'] = tb # Добавляем tb в словарь спутника
                tasks.append(r.hset(sat['R'], mapping=sat))

        if tasks:
            await asyncio.gather(*tasks)
            print(f"\nУспешно записано обновлений в Redis: {len(tasks)}")
        else:
            print("\nНичего не записано (списки спутников пусты).")

if __name__ == '__main__':
    asyncio.run(main())
