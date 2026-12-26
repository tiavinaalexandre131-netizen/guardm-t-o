import json, urllib.request, urllib.parse, threading, traceback, math, datetime
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.core.window import Window

Window.clearcolor=(0.22,0.30,0.38,1)
OLIVE=(0.30,0.42,0.18,1); DARK=(0.05,0.08,0.05,0.85); GREEN=(0.65,1,0.65,1); RED=(0.65,0.15,0.10,1)

W={
 "fr":{0:"Ensoleille",1:"Presque ensoleille",2:"Partiellement nuageux",3:"Nuageux",45:"Brouillard",48:"Brouillard",51:"Bruine",53:"Bruine",55:"Bruine",61:"Pluie",63:"Pluie",65:"Forte pluie",71:"Neige",73:"Neige",75:"Forte neige",80:"Averses",81:"Averses",82:"Fortes averses",95:"Orage",96:"Orage",99:"Fort orage"},
 "mg":{0:"Masoandro",1:"Saika masoandro",2:"Rahona kely",3:"Rahona be",45:"Zavona",48:"Zavona",51:"Orana madinika",53:"Orana madinika",55:"Orana madinika",61:"Orana",63:"Orana",65:"Orana be",71:"Neige",73:"Neige",75:"Neige be",80:"Orana tampoka",81:"Orana tampoka",82:"Orana be",95:"Orage",96:"Orage",99:"Orage be"}
}

def bg_for(code):
    if code in (0,1): return (0.05,0.42,0.78,1)
    if code in (2,3,45,48): return (0.32,0.40,0.48,1)
    if code in (51,53,55,61,63,65,80,81,82): return (0.16,0.26,0.38,1)
    if code in (71,73,75): return (0.55,0.68,0.82,1)
    if code in (95,96,99): return (0.14,0.10,0.32,1)
    return (0.22,0.30,0.38,1)

def get_json(url,params):
    full=url+"?"+urllib.parse.urlencode(params)
    with urllib.request.urlopen(full,timeout=15) as r:
        return json.loads(r.read().decode())

def utm(lat,lon):
    a=6378137.0; f=1/298.257223563; k0=0.9996; e2=f*(2-f)
    zone=int((lon+180)/6)+1
    lon0=math.radians((zone-1)*6-180+3); latr=math.radians(lat); lonr=math.radians(lon)
    N=a/math.sqrt(1-e2*math.sin(latr)**2); T=math.tan(latr)**2
    C=e2/(1-e2)*math.cos(latr)**2; A=math.cos(latr)*(lonr-lon0)
    M=a*((1-e2/4-3*e2**2/64)*latr-(3*e2/8+3*e2**2/32)*math.sin(2*latr)+(15*e2**2/256)*math.sin(4*latr))
    x=k0*N*(A+(1-T+C)*A**3/6)+500000
    y=k0*(M+N*math.tan(latr)*(A**2/2+(5-T+9*C)*A**4/24))
    if lat<0: y+=10000000
    return f"{zone}{'S' if lat<0 else 'N'} {int(x)}E {int(y)}N"

def dist_az(lat1,lon1,lat2,lon2):
    R=6371000; p1,p2=math.radians(lat1),math.radians(lat2)
    dp=math.radians(lat2-lat1); dl=math.radians(lon2-lon1)
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    d=2*R*math.asin(math.sqrt(a))
    y=math.sin(dl)*math.cos(p2); x=math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(dl)
    return d,(math.degrees(math.atan2(y,x))+360)%360

def dname(deg):
    return ["N","NE","E","SE","S","SO","O","NO"][int((deg+22.5)%360//45)]

class Glass(BoxLayout):
    def __init__(self,alpha=0.20,**kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(1,1,1,alpha)
            self.rect=RoundedRectangle(pos=self.pos,size=self.size,radius=[24])
        self.bind(pos=self.up,size=self.up)
    def up(self,*a):
        self.rect.pos=self.pos; self.rect.size=self.size

class Finale(BoxLayout):
    def __init__(self,**kw):
        super().__init__(orientation="vertical",padding=14,spacing=10,**kw)
        self.lang="fr"; self.module="METEO"; self.copied=""
        self.city={"name":"Toamasina","country":"Madagascar","latitude":-18.1492,"longitude":49.4023}
        self.data=None; self.waypoints=[]; self.journal=[]; self.track=[]; self.tracking=False

        top=BoxLayout(size_hint_y=None,height=48,spacing=8)
        title=Label(text="GUARDMETEO TACTICAL",font_size=19,bold=True,color=(1,1,1,1),halign="left")
        title.bind(size=title.setter("text_size"))
        bl=Button(text="MG/FR",size_hint_x=None,width=95,font_size=16,background_color=OLIVE,bold=True)
        bl.bind(on_press=self.toggle_lang)
        top.add_widget(title); top.add_widget(bl); self.add_widget(top)

        hero=Glass(orientation="vertical",padding=16,spacing=2,size_hint_y=None,height=215)
        self.hero_city=Label(text="Toamasina",font_size=28,bold=True,color=(1,1,1,1),halign="left",size_hint_y=None,height=40)
        self.hero_city.bind(size=self.hero_city.setter("text_size"))
        mid=BoxLayout(size_hint_y=None,height=110)
        self.big_temp=Label(text="--°",font_size=95,bold=True,color=(1,1,1,1),size_hint_x=0.45,halign="left")
        right=BoxLayout(orientation="vertical")
        self.cond=Label(text="",font_size=26,color=(1,1,1,1),halign="left")
        self.cond.bind(size=self.cond.setter("text_size"))
        self.feels=Label(text="",font_size=19,color=(1,1,1,0.9),halign="left")
        self.feels.bind(size=self.feels.setter("text_size"))
        right.add_widget(self.cond); right.add_widget(self.feels)
        mid.add_widget(self.big_temp); mid.add_widget(right)
        self.hero_coord=Label(text="",font_size=16,color=(0.85,1,0.85,1),halign="left",size_hint_y=None,height=32)
        self.hero_coord.bind(size=self.hero_coord.setter("text_size"))
        hero.add_widget(self.hero_city); hero.add_widget(mid); hero.add_widget(self.hero_coord)
        self.add_widget(hero)

        self.search=TextInput(hint_text="Ville monde entier / Tanana maneran-tany",multiline=False,
            size_hint_y=None,height=54,font_size=18,padding=[14,14],
            background_color=(1,1,1,1),foreground_color=(0,0,0,1))
        self.add_widget(self.search)

        row=BoxLayout(size_hint_y=None,height=56,spacing=8)
        bs=Button(text="RECHERCHER",background_color=OLIVE,bold=True,font_size=17)
        bs.bind(on_press=self.search_city)
        bg=Button(text="GPS EXACT",background_color=RED,bold=True,font_size=17)
        bg.bind(on_press=self.start_gps)
        row.add_widget(bs); row.add_widget(bg); self.add_widget(row)

        self.cities=BoxLayout(orientation="vertical",spacing=5,size_hint_y=None)
        self.cities.bind(minimum_height=self.cities.setter("height"))
        cs=ScrollView(size_hint_y=None,height=0); cs.add_widget(self.cities); self.add_widget(cs)
        self.cities_scroll=cs

        card=Glass(alpha=0.16,orientation="vertical",padding=16)
        self.main=Label(text="Chargement...",font_size=24,color=(1,1,1,1),valign="top",line_height=1.35)
        self.main.bind(size=self.main.setter("text_size"))
        sc=ScrollView(); sc.add_widget(self.main); card.add_widget(sc)
        self.add_widget(card)

        for items in [[("WAYPOINT",self.add_waypoint),("TRACK",self.toggle_track),("SOS",self.copy_sos)],
                      [("JOURNAL",self.add_journal),("RAPPORT",self.copy_report),("OFFLINE",self.save_offline)]]:
            box=BoxLayout(size_hint_y=None,height=52,spacing=6)
            for txt,fn in items:
                b=Button(text=txt,background_color=DARK,color=GREEN,bold=True,font_size=15)
                b.bind(on_press=fn); box.add_widget(b)
            self.add_widget(box)

        nav=BoxLayout(size_hint_y=None,height=60,spacing=5)
        for name in ["CARTE","TOPO","METEO","BOUSSOLE","PLUS"]:
            b=Button(text=name,background_color=OLIVE if name=="METEO" else DARK,
                     color=(1,1,1,1),bold=True,font_size=15)
            b.bind(on_press=lambda x,n=name:self.set_module(n))
            nav.add_widget(b)
        self.add_widget(nav)
        Clock.schedule_once(lambda dt:self.load(self.city),0.5)

    def toggle_lang(self,x):
        self.lang="mg" if self.lang=="fr" else "fr"
        self.render()

    def set_module(self,name):
        self.module=name; self.render()

    def search_city(self,x):
        name=self.search.text.strip()
        if name:
            self.main.text="Recherche / Mitady..."
            threading.Thread(target=self._search,args=(name,),daemon=True).start()

    def _search(self,name):
        try:
            d=get_json("https://geocoding-api.open-meteo.com/v1/search",
                       {"name":name,"count":6,"language":"fr","format":"json"})
            Clock.schedule_once(lambda dt:self.show_cities(d.get("results",[])))
        except Exception:
            Clock.schedule_once(lambda dt:setattr(self.main,"text",traceback.format_exc()))

    def show_cities(self,res):
        self.cities_scroll.height=140
        self.cities.clear_widgets()
        if not res:
            self.main.text="Introuvable / Tsy hita"; return
        self.main.text="Choisissez / Safidio:"
        for c in res:
            b=Button(text=f"{c['name']}, {c.get('country','')}",size_hint_y=None,height=48,font_size=17,
                     background_color=DARK,color=GREEN)
            b.bind(on_press=lambda x,city=c:self.pick(city))
            self.cities.add_widget(b)

    def pick(self,city):
        self.cities_scroll.height=0
        self.load(city)

    def start_gps(self,x):
        self.main.text="GPS..."
        try:
            from android.permissions import request_permissions,Permission
            request_permissions([Permission.ACCESS_FINE_LOCATION,Permission.ACCESS_COARSE_LOCATION])
        except Exception: pass
        try:
            from plyer import gps
            gps.configure(on_location=self.on_gps,on_status=lambda s,m:None)
            gps.start(minTime=1000,minDistance=0)
        except Exception:
            self.main.text="GPS: APK final / rehefa APK tena izy"

    def on_gps(self,**kw):
        if kw.get("lat") is None: return
        if self.tracking: self.track.append((kw["lat"],kw["lon"]))
        city={"name":"GPS","country":"","latitude":kw["lat"],"longitude":kw["lon"],
              "altitude":kw.get("altitude"),"speed":kw.get("speed"),"bearing":kw.get("bearing")}
        threading.Thread(target=self._reverse,args=(city,),daemon=True).start()

    def _reverse(self,city):
        try:
            d=get_json("https://api.bigdatacloud.net/data/reverse-geocode-client",
                       {"latitude":city["latitude"],"longitude":city["longitude"],"localityLanguage":self.lang})
            city["name"]=d.get("city") or d.get("locality") or "GPS"
            city["country"]=d.get("countryName","")
        except Exception: pass
        Clock.schedule_once(lambda dt:self.load(city))

    def load(self,city):
        self.city=city; self.hero_city.text=city["name"]
        self.main.text="Chargement / Mitondra..."
        threading.Thread(target=self._weather,args=(city,),daemon=True).start()

    def _weather(self,city):
        try:
            d=get_json("https://api.open-meteo.com/v1/forecast",{
                "latitude":city["latitude"],"longitude":city["longitude"],
                "current":"temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m",
                "hourly":"visibility,temperature_2m,precipitation_probability,wind_speed_10m",
                "daily":"sunrise,sunset,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max",
                "timezone":"auto","forecast_days":7})
            self.data=d
            Clock.schedule_once(lambda dt:self.render())
        except Exception:
            Clock.schedule_once(lambda dt:setattr(self.main,"text",traceback.format_exc()))

    def add_waypoint(self,x):
        wp=dict(self.city); wp["time"]=datetime.datetime.now().strftime("%H:%M")
        self.waypoints.append(wp); self.module="TOPO"; self.render()

    def add_journal(self,x):
        self.journal.append(f"{datetime.datetime.now().strftime('%d/%m %H:%M')} - {self.city['name']} - OK")
        self.module="PLUS"; self.render()

    def copy_sos(self,x):
        lat,lon=self.city["latitude"],self.city["longitude"]
        self.copied=f"SOS {self.city['name']} LAT {lat:.6f} LON {lon:.6f} UTM {utm(lat,lon)}"
        self.main.text="SOS pret / Vonona ny SOS\n\n"+self.copied

    def toggle_track(self,x):
        self.tracking=not self.tracking
        if self.tracking:
            self.track.append((self.city["latitude"],self.city["longitude"]))
            self.main.text="TRACK ON - mirakitra lalana\nTsindrio TRACK indray hijanonana"
        else:
            gpx='<?xml version="1.0"?><gpx version="1.1"><trk><trkseg>'
            for lat,lon in self.track:
                gpx+=f'<trkpt lat="{lat}" lon="{lon}"></trkpt>'
            gpx+="</trkseg></trk></gpx>"; self.copied=gpx
            self.main.text=f"TRACK OFF - {len(self.track)} points\nGPX pret / Vonona ny GPX"

    def copy_report(self,x):
        lat,lon=self.city["latitude"],self.city["longitude"]
        report=(f"RAPPORT GUARDMETEO TACTICAL\n{self.city['name']}\nLAT {lat:.6f} LON {lon:.6f}\n"
                f"UTM {utm(lat,lon)}\nWaypoints: {len(self.waypoints)}\nTrack: {len(self.track)}\n"
                f"Journal:\n"+"\n".join(self.journal))
        self.copied=report
        self.main.text="RAPPORT pret / Vonona ny rapport\n\n"+report

    def save_offline(self,x):
        try:
            with open("guardmeteo_offline.json","w") as f:
                json.dump({"city":self.city,"data":self.data,"waypoints":self.waypoints,
                           "journal":self.journal,"track":self.track},f)
            self.main.text="OFFLINE sauvegarde / Voatahiry\nMeteo + waypoints + journal + track"
        except Exception:
            self.main.text=traceback.format_exc()

    def render(self):
        if not self.data: return
        fr=self.lang=="fr"; c=self.data["current"]; daily=self.data["daily"]; hourly=self.data["hourly"]
        lat,lon=self.city["latitude"],self.city["longitude"]
        alt=self.city.get("altitude") or self.data.get("elevation",0)
        vis=hourly["visibility"][0]/1000 if hourly.get("visibility") else 0
        wd=c["wind_direction_10m"]; code=c.get("weather_code",3)
        Window.clearcolor=bg_for(code)
        self.hero_city.text=f"{self.city['name']}, {self.city.get('country','')}"
        self.big_temp.text=f"{round(c['temperature_2m'])}°"
        self.cond.text=W[self.lang].get(code,"")
        self.feels.text=(f"Ressenti {round(c['apparent_temperature'])}°  Vent {c['wind_speed_10m']} km/h"
                         if fr else f"Tsapa ho {round(c['apparent_temperature'])}°  Rivotra {c['wind_speed_10m']} km/h")
        self.hero_coord.text=f"LAT {lat:.5f}  LON {lon:.5f}  UTM {utm(lat,lon)}  ALT {round(alt)}m"

        if self.module=="CARTE":
            txt=(f"CARTE REELLE\n{self.city['name']}\nLAT {lat:.6f} LON {lon:.6f}\nUTM {utm(lat,lon)}\n\n"
                 f"OpenStreetMap:\nhttps://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=14/{lat}/{lon}\n\n"
                 f"Satellite:\nhttps://www.google.com/maps/@{lat},{lon},14z/data=!3m1!1e3\n\n"
                 +("Carte satellite/topo offline integree: APK final."
                   if fr else "Carte satellite/topo offline tafiditra: APK final."))
        elif self.module=="TOPO":
            txt=f"TOPO\nLAT {lat:.6f}\nLON {lon:.6f}\nUTM {utm(lat,lon)}\nALT {round(alt)} m\n\nWAYPOINTS ({len(self.waypoints)})\n"
            for i,wp in enumerate(self.waypoints,1):
                d,az=dist_az(lat,lon,wp["latitude"],wp["longitude"])
                txt+=f"{i}. {wp['name']} {wp.get('time','')} - {round(d)}m - Az {round(az)}° {dname(az)}\n"
            if not self.waypoints: txt+="Appuyez WAYPOINT / Tsindrio WAYPOINT\n"
            txt+=f"\nTRACK {'ON' if self.tracking else 'OFF'} - {len(self.track)} points"
        elif self.module=="BOUSSOLE":
            bearing=self.city.get("bearing")
            txt=(f"BOUSSOLE\n\nNORD 0°   EST 90°\nSUD 180°   OUEST 270°\n\n"
                 f"{'Vent' if fr else 'Rivotra'} {dname(wd)} {round(wd)}°\n"
                 f"Cap GPS {round(bearing) if bearing else '--'}°\n"
                 f"Vitesse GPS {self.city.get('speed') or '--'} m/s\n\n"
                 +("Boussole magnetique: APK final avec capteur."
                   if fr else "Boussole magnetique: APK final miaraka amin'ny capteur."))
        elif self.module=="PLUS":
            txt=("PATROUILLE / SANTE / SURVIE / COMMS\n\n"
                 "CHECKLIST: eau, nourriture, batterie, lampe, trousse, carte offline, radio\n"
                 "SANTE: hemorragie, fracture, insolation, deshydratation\n"
                 "SURVIE: eau 3L/personne/jour si chaleur, abri, SOS\n"
                 "COMMS: Alpha Bravo Charlie Delta Echo Foxtrot\n"
                 "MESSAGE: lieu + heure + situation + besoin + meteo\n\nJOURNAL\n")
            txt+="\n".join(self.journal) if self.journal else "Appuyez JOURNAL / Tsindrio JOURNAL"
        else:
            txt=(f"METEO TACTIQUE  {c['time']}\n"
                 f"Vent/Rivotra {dname(wd)} {round(wd)}° {c['wind_speed_10m']} km/h\n"
                 f"Rafales {c['wind_gusts_10m']} km/h  Pluie/Orana {c['precipitation']} mm\n"
                 f"Visibilite {round(vis,1)} km  Humidite {c['relative_humidity_2m']}%\n"
                 f"Pression {c['pressure_msl']} hPa\n"
                 f"Soleil {daily['sunrise'][0][11:16]} - {daily['sunset'][0][11:16]}\n"
                 f"Min/Max {round(daily['temperature_2m_min'][0])}/{round(daily['temperature_2m_max'][0])}°\n\n"
                 f"7 JOURS / ANDRO\n")
            for i in range(7):
                txt+=(f"{daily['time'][i]} {round(daily['temperature_2m_min'][i])}/"
                      f"{round(daily['temperature_2m_max'][i])}° pluie {daily['precipitation_probability_max'][i]}% "
                      f"vent {daily['wind_speed_10m_max'][i]} km/h\n")
            txt+="\n12 HEURES / ORA\n"
            now=c["time"][:13]; start=0
            for i,h in enumerate(hourly["time"]):
                if h[:13]>=now:
                    start=i; break
            for i in range(start,min(start+12,len(hourly["time"]))):
                txt+=(f"{hourly['time'][i][11:16]}  {round(hourly['temperature_2m'][i])}°  "
                      f"pluie {hourly['precipitation_probability'][i]}%  vent {hourly['wind_speed_10m'][i]} km/h\n")
        self.main.text=txt

class FinaleApp(App):
    def build(self): return Finale()

FinaleApp().run()
