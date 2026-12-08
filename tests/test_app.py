import re
import unittest
from datetime import datetime
from unittest.mock import patch

import app as flask_app
from pdf_service import PdfService
from repositories import LaporanRepository


class TestPdfDanRoutes(unittest.TestCase):
    def setUp(self):
        flask_app.app.config['TESTING'] = True
        self.client = flask_app.app.test_client()
        self.pdf = PdfService()

    def test_pdf_kwitansi_penjualan_dan_pembelian(self):
        sampel = {
            'id': 12,
            'tanggal': datetime(2026, 12, 8, 14, 30),
            'jumlah': 3,
            'harga_satuan': 15000,
            'total': 45000,
            'bayar': 50000,
            'kembalian': 5000,
            'kode_barang': 'BRG01',
            'nama_barang': 'Pulpen Gel',
            'merk': 'Snowman',
            'nama_orang': 'Budi Santoso',
            'telepon_orang': '08123456789',
            'alamat_orang': 'Jl. Merdeka No. 10',
        }
        for jenis in ('penjualan', 'pembelian'):
            hasil = self.pdf.buat_kwitansi_pdf(jenis, sampel, nama_petugas='Administrator Toko')
            self.assertTrue(hasil.startswith(b'%PDF-'))
            self.assertGreater(len(hasil), 800)

    def test_pdf_laporan_penjualan_semua_periode(self):
        sampel_laporan = {
            'periode': 'bulanan',
            'nilai_filter': '2026-12',
            'label_periode': 'Desember 2026',
            'jumlah_transaksi': 1,
            'total_item': 2,
            'total_omzet': 30000,
            'total_modal': 20000,
            'estimasi_laba': 10000,
            'rows': [
                {
                    'id': 1,
                    'tanggal': datetime(2026, 12, 8, 10, 0),
                    'kode_barang': 'BRG01',
                    'nama_barang': 'Pulpen Gel',
                    'merk': 'Snowman',
                    'nama_pelanggan': 'Budi Santoso',
                    'jumlah': 2,
                    'harga_beli': 10000,
                    'harga_satuan': 15000,
                    'total': 30000,
                    'bayar': 30000,
                    'kembalian': 0,
                    'laba': 10000,
                }
            ],
        }
        for periode in ('harian', 'bulanan', 'tahunan'):
            data = dict(sampel_laporan, periode=periode)
            hasil = self.pdf.buat_laporan_penjualan_pdf(data, nama_petugas='Petugas Kasir')
            self.assertTrue(hasil.startswith(b'%PDF-'))
            self.assertGreater(len(hasil), 1000)

    def test_rentang_periode_laporan(self):
        mulai, selesai, label = LaporanRepository._rentang_periode('harian', '2026-12-08')
        self.assertEqual((mulai, selesai, label), (datetime(2026, 12, 8), datetime(2026, 12, 9), '08 Desember 2026'))

        mulai, selesai, label = LaporanRepository._rentang_periode('bulanan', '2026-12')
        self.assertEqual((mulai, selesai, label), (datetime(2026, 12, 1), datetime(2027, 1, 1), 'Desember 2026'))

        mulai, selesai, label = LaporanRepository._rentang_periode('tahunan', '2026')
        self.assertEqual((mulai, selesai, label), (datetime(2026, 1, 1), datetime(2027, 1, 1), 'Tahun 2026'))

    def test_redirect_ke_login_jika_belum_masuk(self):
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers['Location'])

    def test_login_logout_dan_akses_pdf_endpoint(self):
        with patch.object(flask_app.user_repo, 'pastikan_tabel_dan_seed'), \
             patch.object(flask_app.user_repo, 'verifikasi_login', return_value={
                 'id': 1, 'username': 'admin', 'nama_lengkap': 'Administrator Toko', 'role': 'admin'
             }):
            halaman_login = self.client.get('/login')
            self.assertEqual(halaman_login.status_code, 200)
            m = re.search(r'name="_csrf_token" value="([^"]+)"', halaman_login.get_data(as_text=True))
            self.assertIsNotNone(m)
            csrf = m.group(1)

            with patch.object(flask_app.laporan_repo, 'dashboard', return_value={
                'total_barang': 0, 'total_stok': 0, 'nilai_persediaan': 0,
                'total_pelanggan': 0, 'total_supplier': 0, 'total_penjualan': 0,
                'omzet_penjualan': 0, 'total_pembelian': 0, 'total_belanja': 0,
                'riwayat_terbaru': [],
            }):
                login_resp = self.client.post(
                    '/login',
                    data={'_csrf_token': csrf, 'username': 'admin', 'password': 'secret'},
                    follow_redirects=True,
                )
                self.assertEqual(login_resp.status_code, 200)
                self.assertIn('Dashboard Kasir Toko', login_resp.get_data(as_text=True))

        with patch.object(flask_app.laporan_repo, 'detail_transaksi', return_value={
            'id': 5, 'tanggal': datetime(2026, 12, 8, 12, 0), 'jumlah': 1,
            'harga_satuan': 10000, 'total': 10000, 'bayar': 10000, 'kembalian': 0,
            'kode_barang': 'BRG01', 'nama_barang': 'Buku', 'merk': 'Sidu',
            'nama_orang': 'Pelanggan A', 'telepon_orang': '081', 'alamat_orang': 'Jl. A',
        }):
            kw_resp = self.client.get('/transaksi/penjualan/5/kwitansi')
            self.assertEqual(kw_resp.status_code, 200)
            self.assertEqual(kw_resp.mimetype, 'application/pdf')
            self.assertTrue(kw_resp.data.startswith(b'%PDF-'))

        with patch.object(flask_app.laporan_repo, 'laporan_penjualan', return_value={
            'periode': 'harian', 'nilai_filter': '2026-12-08', 'label_periode': '08 Desember 2026',
            'jumlah_transaksi': 0, 'total_item': 0, 'total_omzet': 0,
            'total_modal': 0, 'estimasi_laba': 0, 'rows': [],
        }):
            lap_html = self.client.get('/laporan/penjualan?periode=harian&tanggal=2026-12-08')
            self.assertEqual(lap_html.status_code, 200)
            self.assertIn('Laporan Penjualan', lap_html.get_data(as_text=True))

            lap_pdf = self.client.get('/laporan/penjualan/pdf?periode=harian&tanggal=2026-12-08')
            self.assertEqual(lap_pdf.status_code, 200)
            self.assertEqual(lap_pdf.mimetype, 'application/pdf')
            self.assertTrue(lap_pdf.data.startswith(b'%PDF-'))


if __name__ == '__main__':
    unittest.main()
