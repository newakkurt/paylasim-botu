# -*- coding: utf-8 -*-
"""İslami X yayıncısı (islami_x.py) ve içerik veri seti testleri."""
import json
import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

import islami_x as ix  # noqa: E402


class IcerikVeriSetiTestleri(unittest.TestCase):
    def test_tum_kategoriler_yeterli_ve_benzersiz(self):
        en_az = {"ayet": 40, "hadis": 30, "dua": 20, "sure": 40, "siyer": 30, "bilgi": 30}
        for slot, adet in en_az.items():
            liste = ix.veri(slot)
            self.assertGreaterEqual(len(liste), adet, f"{slot} için yeterli kayıt yok")
            kimlikler = [json.dumps(x, sort_keys=True, ensure_ascii=False) for x in liste]
            self.assertEqual(len(kimlikler), len(set(kimlikler)), f"{slot} içinde tekrar eden kayıt var")

    def test_ayet_alanlari(self):
        for a in ix.veri("ayet"):
            for alan in ("sure_no", "ayet_no", "sure_tr", "sure_en", "sure_ar", "ar", "tr", "en"):
                self.assertTrue(str(a.get(alan, "")).strip(), f"ayet {a.get('ref')} eksik alan: {alan}")

    def test_hadis_ve_dua_kaynakli(self):
        for slot in ("hadis", "dua"):
            for k in ix.veri(slot):
                if k.get("tur") == "kuran":
                    continue
                self.assertTrue(k.get("tr") and k.get("en") and k.get("ar"), f"{slot} metin eksik: {k.get('id')}")
                self.assertTrue(k.get("kaynak_tr") and k.get("derece_tr"), f"{slot} kaynak/derece eksik: {k.get('id')}")
                derece = k["derece_tr"].lower()
                for kotu in ("zayıf", "mevzu", "münker", "uydurma"):
                    self.assertNotIn(kotu, derece, f"{slot} zayıf kayıt içeriyor: {k.get('id')}")


class TweetTestleri(unittest.TestCase):
    def test_120_gunun_tum_tweetleri_280_sinirinda(self):
        for gun_sayisi in range(120):
            gun = ix.BASLANGIC + timedelta(days=gun_sayisi)
            gonderiler = ix.o_gunun_gonderileri(gun)
            self.assertEqual([g["slot"] for g in gonderiler], ix.SLOT_ADLARI)
            hatalar = ix.gonderileri_dogrula(gonderiler)
            self.assertEqual(hatalar, [], f"{gun}: {hatalar}")
            for g in gonderiler:
                self.assertGreaterEqual(len(g["tweets"]), 2, f"{gun} {g['slot']}: thread çok kısa")
                for t in g["tweets"]:
                    self.assertTrue(t.strip())
                    self.assertLessEqual(ix.x_uzunluk(t), 280)

    def test_dongu_tum_icerikleri_kapsar(self):
        for slot in ix.SLOT_ADLARI:
            adet = len(ix.veri(slot))
            gorulen = {ix.gun_indeksi(ix.BASLANGIC + timedelta(days=d)) % adet for d in range(adet)}
            self.assertEqual(len(gorulen), adet, f"{slot}: döngü tüm kayıtları kapsamıyor")

    def test_uc_dilli_thread_ve_hashtag(self):
        gun = ix.BASLANGIC
        gonderiler = {g["slot"]: g["tweets"] for g in ix.o_gunun_gonderileri(gun)}
        for slot in ("ayet", "hadis", "dua", "sure"):
            self.assertEqual(len(gonderiler[slot]), 3, f"{slot} 3 tweet olmalı (TR+EN+AR)")
        # Sıra: Türkçe → İngilizce → Arapça
        self.assertIn("#GününAyeti", gonderiler["ayet"][0])
        self.assertIn("#VerseOfTheDay", gonderiler["ayet"][1])
        self.assertTrue(gonderiler["ayet"][2].startswith("﴿"))
        self.assertIn("GÜNÜN HADİSİ", gonderiler["hadis"][0])
        self.assertIn("HADITH OF THE DAY", gonderiler["hadis"][1])
        self.assertIn("حَدِيثُ الْيَوْمِ", gonderiler["hadis"][2])
        self.assertIn("GÜNÜN DUASI", gonderiler["dua"][0])
        self.assertIn("DUA OF THE DAY", gonderiler["dua"][1])
        self.assertIn("دُعَاءُ الْيَوْمِ", gonderiler["dua"][2])
        self.assertIn("GÜNÜN SURESİ", gonderiler["sure"][0])
        self.assertIn("SURAH OF THE DAY", gonderiler["sure"][1])
        self.assertIn("سُورَةُ الْيَوْمِ", gonderiler["sure"][2])
        # Siyer ve bilgi 2 tweet (TR+EN)
        self.assertEqual(len(gonderiler["siyer"]), 2)
        self.assertEqual(len(gonderiler["bilgi"]), 2)

    def test_gun_indeksi_baslangictan_once_sifir(self):
        self.assertEqual(ix.gun_indeksi(date(2027, 1, 1)), 0)
        self.assertEqual(ix.gun_indeksi(ix.BASLANGIC), 0)
        self.assertEqual(ix.gun_indeksi(ix.BASLANGIC + timedelta(days=3)), 3)

    def test_kart_gonderileri_metinleri_sinirda(self):
        for gun_sayisi in range(120):
            gun = ix.BASLANGIC + timedelta(days=gun_sayisi)
            gonderiler = ix.kart_gonderileri(gun)
            self.assertEqual([g["slot"] for g in gonderiler], ix.SLOT_ADLARI)
            for g in gonderiler:
                self.assertTrue(g["caption"].strip())
                self.assertLessEqual(ix.x_uzunluk(g["caption"]), 280, f"{gun} {g['slot']}")
                self.assertLessEqual(len(g["caption"]), 280, f"{gun} {g['slot']}")
        # Kart gönderisinin metni, eski thread'in Türkçe tweet'iyle aynı olmalı
        gun = ix.BASLANGIC
        eski = ix.o_gunun_gonderileri(gun)
        yeni = ix.kart_gonderileri(gun)
        for a, b in zip(eski, yeni):
            self.assertEqual(a["tweets"][0], b["caption"])

    def test_kart_html_uc_dili_icerir(self):
        import html as _html
        import islami_kart

        gun = ix.BASLANGIC
        kayitlar = islami_kart.gunun_kayitlari(gun)
        ornek_metin = {
            "ayet": kayitlar["ayet"]["tr"],
            "hadis": kayitlar["hadis"]["tr"],
            "dua": kayitlar["dua"]["tr"],
            "sure": kayitlar["sure"]["tema_tr"],
            "siyer": kayitlar["siyer"]["metin_tr"],
            "bilgi": kayitlar["bilgi"]["metin_tr"],
        }
        for slot in ("ayet", "hadis", "dua", "sure", "siyer", "bilgi"):
            sayfa = islami_kart.html_uret(slot, kayitlar[slot])
            self.assertIn("TÜRKÇE", sayfa)
            self.assertIn("ENGLISH", sayfa)
            self.assertIn(_html.escape(ornek_metin[slot][:20], quote=False), sayfa)
            self.assertIn('class="content"', sayfa)
            self.assertIn("dataset.hazir", sayfa)
        # Arapça asıl metin ayet ve sure kartlarında bulunmalı
        self.assertIn(_html.escape(kayitlar["ayet"]["ar"][:18], quote=False), islami_kart.html_uret("ayet", kayitlar["ayet"]))
        self.assertIn(_html.escape(kayitlar["sure"]["ad_ar"][:18], quote=False), islami_kart.html_uret("sure", kayitlar["sure"]))
        # Siyer ve bilgi kartlarında Arapça etiket bulunur
        self.assertIn("السيرة النبوية", islami_kart.html_uret("siyer", kayitlar["siyer"]))
        self.assertIn("معلومة دينية", islami_kart.html_uret("bilgi", kayitlar["bilgi"]))


class ZamanlamaTestleri(unittest.TestCase):
    def _zaman(self, yil, ay, gun, saat, dakika=0):
        return datetime(yil, ay, gun, saat, dakika, tzinfo=ix.TZ)

    def test_ilk_gun_icin_planlama(self):
        durum = {"planlar": {}}
        # 2 Ocak 22:30 TR → 3 Ocak sabahı planlanabilir (8.5 saat sonra)
        self.assertEqual(ix.planlanacak_gun(durum, self._zaman(2027, 1, 2, 22, 30)), date(2027, 1, 3))
        # 2 Ocak 08:00 TR → 3 Ocak için çok erken (23 saat)
        self.assertIsNone(ix.planlanacak_gun({"planlar": {}}, self._zaman(2027, 1, 2, 8, 0)))

    def _gune_yaz(self, durum, gun, slotlar=None):
        kayit = durum["planlar"].setdefault(gun.isoformat(), {})
        for s in (slotlar or ix.SLOT_ADLARI):
            kayit[s] = {"post_id": "test"}

    def test_iki_gun_ust_uste_kuyruga_eklenmez(self):
        durum = {"planlar": {}}
        self._gune_yaz(durum, date(2027, 1, 3))
        # 3 Ocak 18:00 TR: 3 Ocak planlı → 4 Ocak planlanabilir (13 saat kala)
        self.assertEqual(ix.planlanacak_gun(durum, self._zaman(2027, 1, 3, 18, 0)), date(2027, 1, 4))
        self._gune_yaz(durum, date(2027, 1, 4))
        # 3 Ocak 20:00 TR: sıradaki 5 Ocak'a 35 saat var → erken, planlanmaz
        self.assertIsNone(ix.planlanacak_gun(durum, self._zaman(2027, 1, 3, 20, 0)))

    def test_geciken_calisma_ayni_gunu_planlar(self):
        durum = {"planlar": {}}
        self._gune_yaz(durum, date(2027, 1, 3))
        # 4 Ocak 01:30 TR: 4 Ocak'ın ilk gönderisine 5.5 saat var
        self.assertEqual(ix.planlanacak_gun(durum, self._zaman(2027, 1, 4, 1, 30)), date(2027, 1, 4))

    def test_kacan_gunler_atlanir(self):
        durum = {"planlar": {}}
        self._gune_yaz(durum, date(2027, 1, 3))
        # 6 Ocak 10:00 TR: 4-5 Ocak kaçtı; 6 Ocak'ın 07:00 ve 10:00'ı geçti, 13:00'ü planlanır
        hedef = ix.planlanacak_gun(durum, self._zaman(2027, 1, 6, 10, 0))
        self.assertEqual(hedef, date(2027, 1, 6))
        kayit = durum["planlar"]["2027-01-06"]
        self.assertTrue(kayit["ayet"].get("atlandi"))
        self.assertTrue(kayit["hadis"].get("atlandi"))
        self.assertNotIn("dua", kayit)
        self.assertTrue(durum["planlar"]["2027-01-04"]["ayet"].get("atlandi"))
        self.assertTrue(durum["planlar"]["2027-01-05"]["bilgi"].get("atlandi"))

    def test_due_at_utc(self):
        self.assertEqual(ix.due_at_utc(date(2027, 1, 3), "ayet"), "2027-01-03T04:00:00.000Z")
        self.assertEqual(ix.due_at_utc(date(2027, 1, 3), "bilgi"), "2027-01-03T19:00:00.000Z")


class BufferSorguTestleri(unittest.TestCase):
    def test_thread_mutasyonu(self):
        q = ix.post_mutation("kanal1", ['ilk "tırnak"', "ikinci\ntweet", "üçüncü"], due_at="2027-01-03T04:00:00.000Z")
        self.assertIn('channelId: "kanal1"', q)
        self.assertIn('mode: customScheduled', q)
        self.assertIn('dueAt: "2027-01-03T04:00:00.000Z"', q)
        self.assertIn("metadata: { twitter: { thread: [", q)
        self.assertIn('{ text: "ikinci\\ntweet" }', q)
        self.assertIn("PostActionSuccess", q)
        self.assertIn("MutationError", q)

    def test_tek_tweet_ve_share_now(self):
        q = ix.post_mutation("kanal1", ["tek"], share_now=True)
        self.assertIn("mode: shareNow", q)
        self.assertNotIn("metadata", q)
        self.assertNotIn("dueAt", q)

    def test_due_at_olmadan_hata(self):
        with self.assertRaises(ValueError):
            ix.post_mutation("kanal1", ["tek"])

    def test_gorsel_ekli_mutasyon(self):
        q = ix.post_mutation("kanal1", ["📖 GÜNÜN AYETİ"], due_at="2027-01-03T04:00:00.000Z", asset_id="asset123")
        self.assertIn('assets: [{ image: { id: "asset123" } }]', q)
        self.assertNotIn("metadata", q)  # tek tweet, thread değil
        self.assertIn("mode: customScheduled", q)
        q2 = ix.post_mutation("kanal1", ["tek"], share_now=True, asset_id="asset456")
        self.assertIn('assets: [{ image: { id: "asset456" } }]', q2)
        self.assertIn("mode: shareNow", q2)


if __name__ == "__main__":
    unittest.main()
