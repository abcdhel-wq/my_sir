# Aplikasi Kasir Toko OOP (Python + Flask + MySQL)

Aplikasi kasir berbasis OOP dengan desain **Swiss Modern Minimalism** (ikon SVG geometris, tipografi terstruktur, dan animasi halus).

## Fitur Utama
- **Autentikasi Pengguna**: Halaman login & logout dengan hashing password (`admin` / `admin123`, `kasir` / `kasir123`).
- **Master Data**: CRUD Barang, Pelanggan, dan Supplier lengkap dengan pencarian cepat.
- **Transaksi Pembelian & Penjualan**: Pembaruan stok atomik dan kalkulasi total/kembalian langsung.
- **Kwitansi / Struk PDF**: Cetak dan unduh kwitansi PDF resmi untuk setiap transaksi penjualan maupun pembelian.
- **Laporan Penjualan PDF**: Filter penjualan **Harian**, **Bulanan**, dan **Tahunan** lengkap dengan ringkasan omzet & estimasi laba kotor serta ekspor PDF.

## Persiapan Database (XAMPP MySQL)
1. Jalankan **Apache** dan **MySQL** di XAMPP Control Panel.
2. Buka phpMyAdmin (`http://localhost/phpmyadmin`) atau MySQL CLI, lalu impor `sql/schema.sql` untuk membuat database `pos_oop`.

## Instalasi & Menjalankan Aplikasi
```bash
cd C:\xampp\htdocs\kasir_oop_Fals
pip install -r requirements.txt
python app.py
```
Lalu buka `http://127.0.0.1:5000` di browser.
