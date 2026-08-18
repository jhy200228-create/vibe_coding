"""
hiking-eta.html의 calc() 로직을 그대로 이식해 가상 데이터 100건을 생성하고
계산 결과를 검증한 뒤 CSV로 저장하는 스크립트.

재현을 위해 랜덤 시드를 고정한다 (SEED=42).
"""
import csv
import math
import random

SEED = 42
N_CASES = 100

REF_PACE_KMH = 4.8
REF_ASCENT_MPH = 600

def calc(distanceKm, ascentM, descentM, paceInput, paceMode, restInput, restMode):
    userPaceKmh = paceInput if paceMode == 'kmh' else (60 / paceInput)
    paceRatio = userPaceKmh / REF_PACE_KMH

    distanceTimeHr = distanceKm / userPaceKmh

    ascentRate = REF_ASCENT_MPH * paceRatio
    ascentTimeHr = (ascentM / ascentRate) if ascentM > 0 else 0

    avgGradePct = (descentM / (distanceKm * 1000)) * 100 if distanceKm > 0 else 0
    if avgGradePct <= 15:
        descentRefRate = 800
    elif avgGradePct <= 25:
        descentRefRate = 800 + (avgGradePct - 15) / (25 - 15) * (600 - 800)
    elif avgGradePct <= 35:
        descentRefRate = 600 + (avgGradePct - 25) / (35 - 25) * (400 - 600)
    else:
        descentRefRate = 400
    descentRate = descentRefRate * paceRatio
    descentTimeHr = (descentM / descentRate) if descentM > 0 else 0

    movingTimeHr = distanceTimeHr + ascentTimeHr + descentTimeHr
    restTimeHr = (restInput / 60) if restMode == 'min' else movingTimeHr * (restInput / 100)
    totalTimeHr = movingTimeHr + restTimeHr

    return {
        'userPaceKmh': userPaceKmh,
        'avgGradePct': avgGradePct,
        'distanceTimeMin': distanceTimeHr * 60,
        'ascentTimeMin': ascentTimeHr * 60,
        'descentTimeMin': descentTimeHr * 60,
        'restTimeMin': restTimeHr * 60,
        'totalTimeMin': totalTimeHr * 60,
    }

def fmt(m):
    m = round(m)
    h = m // 60
    mm = m % 60
    if h <= 0:
        return f"{mm}분"
    if mm == 0:
        return f"{h}시간"
    return f"{h}시간 {mm}분"

def gen_case(rng, idx):
    # 실제 등산 코스에서 나올 법한 범위로 랜덤 생성
    distance = round(rng.uniform(1.0, 25.0), 1)

    # 코스 특성: 왕복형(오르막≈내리막), 편도형(한쪽으로 치우침), 완전평지 드물게 섞기
    profile = rng.choices(['round_trip', 'one_way_up', 'one_way_down', 'flat'],
                           weights=[55, 15, 15, 15])[0]
    if profile == 'flat':
        ascent = 0
        descent = 0
    elif profile == 'round_trip':
        base = rng.uniform(50, 1200)
        ascent = round(base)
        descent = round(base * rng.uniform(0.8, 1.2))
    elif profile == 'one_way_up':
        ascent = round(rng.uniform(200, 1500))
        descent = round(rng.uniform(0, 200))
    else:  # one_way_down
        ascent = round(rng.uniform(0, 200))
        descent = round(rng.uniform(200, 1500))

    paceMode = rng.choice(['kmh', 'minkm'])
    if paceMode == 'kmh':
        paceInput = round(rng.uniform(1.5, 6.0), 1)
    else:
        paceInput = round(rng.uniform(10, 40))

    restMode = rng.choice(['min', 'pct'])
    if restMode == 'min':
        restInput = round(rng.uniform(0, 120))
    else:
        restInput = round(rng.uniform(0, 40))

    return {
        'id': idx,
        'profile': profile,
        'distance': distance,
        'ascent': ascent,
        'descent': descent,
        'paceInput': paceInput,
        'paceMode': paceMode,
        'restInput': restInput,
        'restMode': restMode,
    }

def main():
    rng = random.Random(SEED)
    rows = []
    anomalies = []

    for i in range(1, N_CASES + 1):
        c = gen_case(rng, i)
        res = calc(c['distance'], c['ascent'], c['descent'],
                   c['paceInput'], c['paceMode'], c['restInput'], c['restMode'])

        row = {**c, **res, 'totalFormatted': fmt(res['totalTimeMin'])}
        rows.append(row)

        # 검증: NaN/Infinity/음수 발생 여부 체크
        for k in ('distanceTimeMin', 'ascentTimeMin', 'descentTimeMin', 'restTimeMin', 'totalTimeMin'):
            v = res[k]
            if math.isnan(v) or math.isinf(v) or v < 0:
                anomalies.append(f"case {i}: {k}={v} (input={c})")

    out_csv = __file__.replace('generate_and_test.py', 'hiking-eta-100-cases.csv')
    fieldnames = ['id', 'profile', 'distance', 'ascent', 'descent', 'paceInput', 'paceMode',
                  'restInput', 'restMode', 'userPaceKmh', 'avgGradePct',
                  'distanceTimeMin', 'ascentTimeMin', 'descentTimeMin', 'restTimeMin',
                  'totalTimeMin', 'totalFormatted']
    with open(out_csv, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (round(row[k], 2) if isinstance(row[k], float) else row[k]) for k in fieldnames})

    totals = [r['totalTimeMin'] for r in rows]
    summary_lines = []
    summary_lines.append(f"생성 케이스 수: {N_CASES} (시드={SEED})")
    summary_lines.append(f"이상치(NaN/Infinity/음수) 발견: {len(anomalies)}건")
    for a in anomalies:
        summary_lines.append(f"  - {a}")
    summary_lines.append(f"총 소요시간(분) 범위: {min(totals):.1f} ~ {max(totals):.1f}")
    summary_lines.append(f"총 소요시간(분) 평균: {sum(totals)/len(totals):.1f}")
    summary_lines.append("")
    summary_lines.append("프로필별 케이스 수:")
    from collections import Counter
    for k, v in Counter(r['profile'] for r in rows).items():
        summary_lines.append(f"  - {k}: {v}건")
    summary_lines.append("")
    summary_lines.append("가장 긴 예상 소요시간 상위 5건:")
    for r in sorted(rows, key=lambda r: -r['totalTimeMin'])[:5]:
        summary_lines.append(f"  #{r['id']}: {r['distance']}km, 오르막{r['ascent']}m/내리막{r['descent']}m, "
                              f"페이스 {r['paceInput']}{r['paceMode']}, 휴식 {r['restInput']}{r['restMode']} -> {r['totalFormatted']}")
    summary_lines.append("")
    summary_lines.append("가장 짧은 예상 소요시간 상위 5건:")
    for r in sorted(rows, key=lambda r: r['totalTimeMin'])[:5]:
        summary_lines.append(f"  #{r['id']}: {r['distance']}km, 오르막{r['ascent']}m/내리막{r['descent']}m, "
                              f"페이스 {r['paceInput']}{r['paceMode']}, 휴식 {r['restInput']}{r['restMode']} -> {r['totalFormatted']}")

    out_summary = __file__.replace('generate_and_test.py', 'summary.txt')
    with open(out_summary, 'w', encoding='utf-8') as f:
        f.write('\n'.join(summary_lines))

    print('\n'.join(summary_lines))
    print(f"\nCSV 저장: {out_csv}")
    print(f"요약 저장: {out_summary}")

if __name__ == '__main__':
    main()
