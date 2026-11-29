from datetime import datetime, timedelta
import os
import threading
import requests

from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput


VAKIT_VARSAYILAN = [
    ("İmsak (Sabah)", "Fajr", "40"),
    ("Güneş", "Sunrise", "0"),
    ("Öğle", "Dhuhr", "10"),
    ("İkindi", "Asr", "15"),
    ("Akşam", "Maghrib", "10"),
    ("Yatsı", "Isha", "10"),
]


class BursaEzanLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=10, spacing=8, **kwargs)
        self.vakit_saatleri = {}
        self.vakit_dakikalari = {}
        self.vakit_muzikleri = {}
        self.vakit_label_widgets = {}
        self.aktif_ses = None

        self.lbl_baslik = Label(
            text="Bursa Ezan Vakti & Alarm Sistemi",
            size_hint_y=None,
            height=42,
            bold=True,
            color=(0.0, 0.9, 1.0, 1),
        )
        self.add_widget(self.lbl_baslik)

        scroll = ScrollView(size_hint=(1, 0.58))
        vakit_kutusu = BoxLayout(orientation="vertical", size_hint_y=None, spacing=6)
        vakit_kutusu.bind(minimum_height=vakit_kutusu.setter("height"))

        for tr_ad, api_ad, varsayilan_dk in VAKIT_VARSAYILAN:
            satir = BoxLayout(orientation="horizontal", size_hint_y=None, height=46, spacing=6)

            lbl = Label(
                text=f"{tr_ad}: --:--",
                size_hint_x=0.45,
                halign="left",
                valign="middle",
                color=(0.0, 1.0, 0.2, 1),
            )
            lbl.bind(size=lbl.setter("text_size"))
            satir.add_widget(lbl)
            self.vakit_label_widgets[tr_ad] = (lbl, api_ad)

            if api_ad != "Sunrise":
                dk_input = TextInput(
                    text=varsayilan_dk,
                    multiline=False,
                    input_filter="int",
                    size_hint_x=0.18,
                    background_color=(0.2, 0.2, 0.2, 1),
                    foreground_color=(1, 1, 1, 1),
                )
                satir.add_widget(dk_input)
                self.vakit_dakikalari[tr_ad] = dk_input

                btn_ses = Button(
                    text="Ses",
                    size_hint_x=0.22,
                    background_color=(0.95, 0.75, 0.1, 1),
                    color=(0, 0, 0, 1),
                )
                btn_ses.bind(on_press=lambda _, v=tr_ad: self.ses_secici_ac(v))
                satir.add_widget(btn_ses)
                self.vakit_muzikleri[tr_ad] = ""
            else:
                satir.add_widget(Label(text="Alarm yok", size_hint_x=0.40, color=(0.6, 0.6, 0.6, 1)))

            vakit_kutusu.add_widget(satir)

        scroll.add_widget(vakit_kutusu)
        self.add_widget(scroll)

        self.lbl_durum = Label(
            text="Durum: Vakitler yükleniyor...",
            size_hint_y=None,
            height=30,
            color=(0.8, 0.8, 0.8, 1),
        )
        self.add_widget(self.lbl_durum)

        self.txt_log = TextInput(
            text="",
            readonly=True,
            size_hint=(1, 0.25),
            background_color=(0.12, 0.12, 0.12, 1),
            foreground_color=(1, 1, 1, 1),
        )
        self.add_widget(self.txt_log)

        btn_guncelle = Button(
            text="Vakitleri Güncelle",
            size_hint_y=None,
            height=48,
            background_color=(0.13, 0.59, 0.95, 1),
            color=(1, 1, 1, 1),
        )
        btn_guncelle.bind(on_press=lambda _: self.vakitleri_cek_thread())
        self.add_widget(btn_guncelle)

        self.vakitleri_cek_thread()
        Clock.schedule_interval(self.saati_kontrol_et, 1)

    def log_ekle(self, mesaj):
        zaman = datetime.now().strftime("%H:%M:%S")
        self.txt_log.text += f"[{zaman}] {mesaj}\n"

    def vakitleri_cek_thread(self):
        threading.Thread(target=self.vakitleri_cek, daemon=True).start()

    def vakitleri_cek(self):
        Clock.schedule_once(lambda _: setattr(self.lbl_durum, "text", "Durum: Bursa vakitleri alınıyor..."))
        try:
            url = "https://api.aladhan.com/v1/timingsByCity?city=Bursa&country=Turkey&method=13"
            resp = requests.get(url, timeout=8)
            if resp.status_code == 200:
                timings = resp.json()["data"]["timings"]
                self.vakit_saatleri = timings
                Clock.schedule_once(lambda _: self._vakit_ekranini_guncelle())
            else:
                Clock.schedule_once(lambda _: setattr(self.lbl_durum, "text", "Durum: Sunucu yanıtı hatalı."))
        except Exception as e:
            Clock.schedule_once(lambda _, err=str(e): setattr(self.lbl_durum, "text", f"Durum: Bağlantı hatası ({err})"))

    def _vakit_ekranini_guncelle(self):
        for tr_ad, (lbl, api_ad) in self.vakit_label_widgets.items():
            saat = self.vakit_saatleri.get(api_ad, "--:--")
            lbl.text = f"{tr_ad}: {saat}"
        self.lbl_durum.text = "Durum: Vakitler güncel, alarmlar aktif."
        self.log_ekle("Bursa namaz vakitleri güncellendi.")

    def ses_secici_ac(self, vakit_adi):
        icerik = BoxLayout(orientation="vertical", spacing=6)
        secici = FileChooserIconView(path="/sdcard", filters=["*.mp3", "*.wav", "*.ogg"])
        icerik.add_widget(secici)

        alt_butonlar = BoxLayout(size_hint_y=None, height=44, spacing=8)
        btn_tamam = Button(text="Seç", background_color=(0.2, 0.75, 0.3, 1))
        btn_iptal = Button(text="İptal", background_color=(0.8, 0.2, 0.2, 1))
        alt_butonlar.add_widget(btn_tamam)
        alt_butonlar.add_widget(btn_iptal)
        icerik.add_widget(alt_butonlar)

        popup = Popup(title=f"{vakit_adi} için Ses Seç", content=icerik, size_hint=(0.92, 0.88))

        def dosya_onayla(_):
            if secici.selection:
                dosya = secici.selection[0]
                self.vakit_muzikleri[vakit_adi] = dosya
                dosya_adi = os.path.basename(dosya)
                self.log_ekle(f"{vakit_adi} sesi ayarlandı: {dosya_adi}")
            popup.dismiss()

        btn_tamam.bind(on_press=dosya_onayla)
        btn_iptal.bind(on_press=popup.dismiss)
        popup.open()

    def saati_kontrol_et(self, _dt):
        if not self.vakit_saatleri:
            return
        simdi = datetime.now()
        for tr_ad, (_, api_ad) in self.vakit_label_widgets.items():
            if api_ad == "Sunrise":
                continue
            saat_str = self.vakit_saatleri.get(api_ad)
            if not saat_str:
                continue
            try:
                dk = int(self.vakit_dakikalari[tr_ad].text or "10")
            except ValueError:
                dk = 10

            try:
                v_zaman = datetime.strptime(saat_str[:5], "%H:%M")
                hedef = simdi.replace(hour=v_zaman.hour, minute=v_zaman.minute, second=0, microsecond=0) - timedelta(minutes=dk)
                if simdi.hour == hedef.hour and simdi.minute == hedef.minute and simdi.second == 0:
                    self.alarm_cal(tr_ad, saat_str[:5], dk)
            except Exception:
                pass

    def alarm_cal(self, vakit_adi, vakit_saati, dk):
        mesaj = f"{vakit_adi} vaktine {dk} dakika kaldı! (Ezan: {vakit_saati})"
        self.log_ekle(f"ALARM: {mesaj}")

        dosya = self.vakit_muzikleri.get(vakit_adi)
        if dosya:
            self.aktif_ses = SoundLoader.load(dosya)
            if self.aktif_ses:
                self.aktif_ses.play()

        kutu = BoxLayout(orientation="vertical", padding=10, spacing=10)
        kutu.add_widget(Label(text=mesaj))
        btn_kapat = Button(text="Sesi Durdur ve Kapat", size_hint_y=None, height=44, background_color=(0.9, 0.2, 0.2, 1))
        kutu.add_widget(btn_kapat)

        popup = Popup(title="Ezan Alarmı", content=kutu, size_hint=(0.85, 0.45), auto_dismiss=False)

        def kapat(_):
            if self.aktif_ses:
                self.aktif_ses.stop()
                self.aktif_ses = None
            popup.dismiss()

        btn_kapat.bind(on_press=kapat)
        popup.open()


class BursaEzanApp(App):
    def build(self):
        return BursaEzanLayout()


if __name__ == "__main__":
    BursaEzanApp().run()
