# -*- coding: utf-8 -*-
"""Generate a shared mock weather dataset (window.WEATHER) for the demo.

Static + offline so every aesthetic renders the SAME data — a fair benchmark.
Condition vocabulary (each style maps these to its own theme/icon/motion):
  clear · partly-cloudy · cloudy · overcast · fog · drizzle · rain · thunderstorm · snow · windy
plus per-location `isNight`.
"""
import json, math, os

DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# id, name, region, condition, baseTemp, dailyAmplitude, humidity, wind(km/h), isNight, summary, weekConds, weekStart
CITIES = [
    ("tokyo","Tokyo","Japan","rain",17,4,88,14,False,
     "Steady rain easing after midnight.",
     ["rain","rain","drizzle","cloudy","overcast","partly-cloudy","cloudy"],2),
    ("kyoto","Kyoto","Japan","fog",13,3,94,6,False,
     "Morning mist settling over the hills.",
     ["fog","cloudy","overcast","drizzle","cloudy","partly-cloudy","clear"],3),
    ("reykjavik","Reykjavik","Iceland","snow",-3,2,90,24,False,
     "Light snow and a biting north wind.",
     ["snow","snow","cloudy","overcast","snow","windy","cloudy"],0),
    ("dubai","Dubai","U.A.E.","clear",38,7,28,10,False,
     "Clear skies, fierce desert heat.",
     ["clear","clear","clear","partly-cloudy","clear","clear","windy"],5),
    ("london","London","United Kingdom","overcast",11,3,80,16,False,
     "Grey and overcast, drizzle by dusk.",
     ["overcast","drizzle","rain","overcast","cloudy","partly-cloudy","cloudy"],1),
    ("singapore","Singapore","Singapore","thunderstorm",28,3,86,12,False,
     "Heavy afternoon thunderstorms.",
     ["thunderstorm","rain","thunderstorm","cloudy","thunderstorm","rain","partly-cloudy"],4),
    ("honolulu","Honolulu","Hawai'i","clear",24,3,70,18,True,
     "Clear night under steady trade winds.",
     ["clear","partly-cloudy","clear","clear","partly-cloudy","clear","clear"],6),
]

WET = {"rain","thunderstorm","drizzle","snow"}

# id -> sunrise(h), sunset(h), windDir(deg), uv, pressure(hPa), visibility(km), aqi
EXTRA = {
    "tokyo":     (5,  18, 200, 2,  1004, 7,  58),
    "kyoto":     (6,  18, 150, 1,  1010, 4,  41),
    "reykjavik": (10, 16, 350, 0,  995,  6,  12),
    "dubai":     (6,  19, 300, 10, 1008, 9,  96),
    "london":    (6,  17, 240, 1,  1001, 8,  37),
    "singapore": (7,  19, 180, 7,  1006, 5,  74),
    "honolulu":  (6,  19, 70,  9,  1015, 16, 18),
}
COMPASS = ["N","NNE","NE","ENE","E","ESE","SE","SSE","S","SSW","SW","WSW","W","WNW","NW","NNW"]

def tod(h, sr, ss):
    if h < sr - 1 or h >= ss + 1: return "night"
    if h < sr + 1: return "dawn"
    if h >= ss - 1: return "dusk"
    return "day"

def pop_for(cond):
    return {"thunderstorm":85,"rain":75,"drizzle":45,"snow":70,"overcast":20,
            "cloudy":12,"fog":15,"partly-cloudy":8,"windy":10,"clear":2}.get(cond,5)

def hourly(base, amp, cond, sr, ss):
    out = []
    for h in range(24):
        # diurnal curve peaking ~15:00, trough ~05:00
        temp = base + amp * math.sin((h - 9) / 24.0 * 2 * math.pi)
        wobble = 0.6 * math.sin(h * 1.7)
        t = round(temp + wobble)
        c = cond
        if cond == "rain" and h in (2, 3, 4): c = "drizzle"
        if cond == "thunderstorm" and h in (8, 9, 10): c = "cloudy"
        if cond == "fog" and h >= 11: c = "cloudy"
        if cond == "clear" and h in (16, 17) and sr < h < ss: c = "partly-cloudy"
        td = tod(h, sr, ss)
        out.append({"t": "%02d:00" % h, "temp": t, "cond": c,
                    "pop": pop_for(c), "night": td == "night", "tod": td})
    return out

def build():
    locs = []
    for (cid, name, region, cond, base, amp, hum, wind, night, summary, wconds, wstart) in CITIES:
        sr, ss, wdir, uv, pres, vis, aqi = EXTRA[cid]
        hrs = hourly(base, amp, cond, sr, ss)
        temps = [x["temp"] for x in hrs]
        hi, lo = max(temps), min(temps)
        cur_h = 21 if night else 14
        days = []
        for i, c in enumerate(wconds):
            dh = hi + (i % 3) - 1 - (2 if c in ("snow","overcast","rain") else 0)
            dl = lo + (i % 2) - (1 if c in ("clear","partly-cloudy") else 0)
            days.append({"day": DOW[(wstart + i) % 7], "hi": dh, "lo": dl,
                         "cond": c, "pop": pop_for(c)})
        locs.append({
            "id": cid, "name": name, "region": region, "isNight": night,
            "current": {
                "temp": hrs[cur_h]["temp"], "feels": hrs[cur_h]["temp"] - (2 if wind > 18 else 0) + (2 if hum > 80 and base > 25 else 0),
                "cond": cond, "hi": hi, "lo": lo, "humidity": hum, "wind": wind,
                "windDir": wdir, "windCompass": COMPASS[round(wdir / 22.5) % 16],
                "sunrise": "%02d:%02d" % (sr, 12 if sr else 0), "sunset": "%02d:%02d" % (ss, 40),
                "sunriseH": sr, "sunsetH": ss, "uv": uv, "pressure": pres, "visibility": vis, "aqi": aqi,
                "summary": summary, "localtime": "21:10" if night else "14:10", "hour": cur_h,
            },
            "hourly": hrs,
            "daily": days,
        })
    data = {
        "generated": "static mock",
        "conditions": ["clear","partly-cloudy","cloudy","overcast","fog","drizzle","rain","thunderstorm","snow","windy"],
        "locations": locs,
    }
    here = os.path.dirname(__file__)
    raw = json.dumps(data, ensure_ascii=False, indent=1)
    open(os.path.join(here, "weather.json"), "w", encoding="utf-8").write(raw)
    open(os.path.join(here, "weather.js"), "w", encoding="utf-8").write("window.WEATHER = " + raw + ";\n")
    print("cities:", len(locs))
    for l in locs:
        print("  %-10s %3d°  %-13s hi%2d lo%2d  %s" % (l["name"], l["current"]["temp"], l["current"]["cond"], l["current"]["hi"], l["current"]["lo"], "night" if l["isNight"] else ""))
    print("wrote weather.js / weather.json  (%.1f KB)" % (len(raw)/1024))

if __name__ == "__main__":
    build()
