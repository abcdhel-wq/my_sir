"""Semua akses baca/tulis master data disimpan dalam repository, bukan route Flask."""
from datetime import datetime, timedelta
from werkzeug.security import check_password_hash, generate_password_hash
from database import Database
from models import Barang, Pelanggan, Supplier, User


class BarangRepository:
    def __init__(self, db: Database):
        self.db = db

    def semua(self):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute('SELECT * FROM masterbarang ORDER BY id DESC')
                return cur.fetchall()
        finally:
            conn.close()

    def cari(self, id_barang: int):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute('SELECT * FROM masterbarang WHERE id=%s', (id_barang,))
                return cur.fetchone()
        finally:
            conn.close()

    def simpan(self, barang: Barang):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute("""INSERT INTO masterbarang
                    (kode_barang,nama,merk,harga_beli,harga_jual,stok)
                    VALUES (%s,%s,%s,%s,%s,%s)""",
                    (barang.kode_barang,barang.nama,barang.merk,
                     barang.harga_beli,barang.harga_jual,barang.stok))
                id_baru = cur.lastrowid
            conn.commit()
            return id_baru
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def ubah(self, id_barang: int, barang: Barang):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute("""UPDATE masterbarang SET kode_barang=%s,nama=%s,
                    merk=%s,harga_beli=%s,harga_jual=%s,stok=%s WHERE id=%s""",
                    (barang.kode_barang,barang.nama,barang.merk,
                     barang.harga_beli,barang.harga_jual,barang.stok,id_barang))
                if cur.rowcount == 0:
                    raise ValueError('Barang tidak ditemukan')
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def hapus(self, id_barang: int):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute('DELETE FROM masterbarang WHERE id=%s', (id_barang,))
                if cur.rowcount == 0:
                    raise ValueError('Barang tidak ditemukan')
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


class KontakRepository:
    """Perilaku CRUD umum; nama tabel tetap (tidak berasal dari input pengguna)."""
    NAMA_TABEL = None
    MODEL = None

    def __init__(self, db: Database):
        self.db = db
        if self.NAMA_TABEL not in ('masterpelanggan', 'mastersupplier'):
            raise ValueError('Repository kontak tidak valid')

    def semua(self):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(f'SELECT * FROM {self.NAMA_TABEL} ORDER BY id DESC')
                return cur.fetchall()
        finally:
            conn.close()

    def cari(self, id_kontak: int):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(f'SELECT * FROM {self.NAMA_TABEL} WHERE id=%s', (id_kontak,))
                return cur.fetchone()
        finally:
            conn.close()

    def simpan(self, kontak):
        if not isinstance(kontak, self.MODEL):
            raise TypeError(f'Data harus berupa objek {self.MODEL.__name__}')
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f'INSERT INTO {self.NAMA_TABEL} (nama,telepon,alamat) VALUES (%s,%s,%s)',
                    (kontak.nama,kontak.telepon,kontak.alamat))
                id_baru = cur.lastrowid
            conn.commit()
            return id_baru
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def ubah(self, id_kontak: int, kontak):
        if not isinstance(kontak, self.MODEL):
            raise TypeError(f'Data harus berupa objek {self.MODEL.__name__}')
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f'UPDATE {self.NAMA_TABEL} SET nama=%s,telepon=%s,alamat=%s WHERE id=%s',
                    (kontak.nama,kontak.telepon,kontak.alamat,id_kontak))
                if cur.rowcount == 0 and self.cari_terkoneksi(cur, id_kontak) is None:
                    raise ValueError('Data tidak ditemukan')
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def cari_terkoneksi(self, cur, id_kontak):
        cur.execute(f'SELECT id FROM {self.NAMA_TABEL} WHERE id=%s', (id_kontak,))
        return cur.fetchone()

    def hapus(self, id_kontak: int):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(f'DELETE FROM {self.NAMA_TABEL} WHERE id=%s', (id_kontak,))
                if cur.rowcount == 0:
                    raise ValueError('Data tidak ditemukan')
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


class PelangganRepository(KontakRepository):
    NAMA_TABEL = 'masterpelanggan'
    MODEL = Pelanggan


class SupplierRepository(KontakRepository):
    NAMA_TABEL = 'mastersupplier'
    MODEL = Supplier


class LaporanRepository:
    """Repository untuk ringkasan dashboard dan riwayat transaksi."""

    def __init__(self, db: Database):
        self.db = db

    def dashboard(self) -> dict:
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """SELECT COUNT(*) AS total_barang,
                              COALESCE(SUM(stok), 0) AS total_stok,
                              COALESCE(SUM(harga_beli * stok), 0) AS nilai_persediaan
                       FROM masterbarang"""
                )
                stat_barang = cur.fetchone()

                cur.execute('SELECT COUNT(*) AS total_pelanggan FROM masterpelanggan')
                stat_pelanggan = cur.fetchone()

                cur.execute('SELECT COUNT(*) AS total_supplier FROM mastersupplier')
                stat_supplier = cur.fetchone()

                cur.execute(
                    """SELECT COUNT(*) AS total_penjualan,
                              COALESCE(SUM(total), 0) AS omzet_penjualan
                       FROM penjualan"""
                )
                stat_penjualan = cur.fetchone()

                cur.execute(
                    """SELECT COUNT(*) AS total_pembelian,
                              COALESCE(SUM(total), 0) AS total_belanja
                       FROM pembelian"""
                )
                stat_pembelian = cur.fetchone()

                cur.execute(
                    """SELECT 'penjualan' AS jenis, p.id, p.tanggal, b.nama AS nama_barang,
                              pl.nama AS nama_orang, p.jumlah, p.total
                       FROM penjualan p
                       JOIN masterbarang b ON b.id = p.barang_id
                       JOIN masterpelanggan pl ON pl.id = p.pelanggan_id
                       UNION ALL
                       SELECT 'pembelian' AS jenis, pb.id, pb.tanggal, b.nama AS nama_barang,
                              s.nama AS nama_orang, pb.jumlah, pb.total
                       FROM pembelian pb
                       JOIN masterbarang b ON b.id = pb.barang_id
                       JOIN mastersupplier s ON s.id = pb.supplier_id
                       ORDER BY tanggal DESC, id DESC
                       LIMIT 10"""
                )
                riwayat_terbaru = cur.fetchall()

            return {
                'total_barang': int(stat_barang['total_barang']),
                'total_stok': int(stat_barang['total_stok']),
                'nilai_persediaan': int(stat_barang['nilai_persediaan']),
                'total_pelanggan': int(stat_pelanggan['total_pelanggan']),
                'total_supplier': int(stat_supplier['total_supplier']),
                'total_penjualan': int(stat_penjualan['total_penjualan']),
                'omzet_penjualan': int(stat_penjualan['omzet_penjualan']),
                'total_pembelian': int(stat_pembelian['total_pembelian']),
                'total_belanja': int(stat_pembelian['total_belanja']),
                'riwayat_terbaru': riwayat_terbaru,
            }
        finally:
            conn.close()

    def riwayat(self, jenis: str):
        if jenis == 'penjualan':
            query = """
                SELECT p.id, p.tanggal, b.kode_barang, b.nama AS nama_barang,
                       pl.nama AS nama_orang, p.jumlah, p.harga_satuan,
                       p.total, p.bayar, p.kembalian
                FROM penjualan p
                JOIN masterbarang b ON b.id = p.barang_id
                JOIN masterpelanggan pl ON pl.id = p.pelanggan_id
                ORDER BY p.id DESC
            """
        elif jenis == 'pembelian':
            query = """
                SELECT pb.id, pb.tanggal, b.kode_barang, b.nama AS nama_barang,
                       s.nama AS nama_orang, pb.jumlah, pb.harga_satuan,
                       pb.total, pb.bayar, pb.kembalian
                FROM pembelian pb
                JOIN masterbarang b ON b.id = pb.barang_id
                JOIN mastersupplier s ON s.id = pb.supplier_id
                ORDER BY pb.id DESC
            """
        else:
            raise ValueError('Jenis transaksi tidak valid')

        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(query)
                return cur.fetchall()
        finally:
            conn.close()

    def detail_transaksi(self, jenis: str, transaksi_id: int):
        """Ambil detail lengkap satu transaksi penjualan atau pembelian untuk kwitansi PDF."""
        if jenis == 'penjualan':
            query = """
                SELECT p.id, p.tanggal, p.jumlah, p.harga_satuan,
                       p.total, p.bayar, p.kembalian,
                       b.kode_barang, b.nama AS nama_barang, b.merk,
                       pl.nama AS nama_orang, pl.telepon AS telepon_orang,
                       pl.alamat AS alamat_orang
                FROM penjualan p
                JOIN masterbarang b ON b.id = p.barang_id
                JOIN masterpelanggan pl ON pl.id = p.pelanggan_id
                WHERE p.id = %s
            """
        elif jenis == 'pembelian':
            query = """
                SELECT pb.id, pb.tanggal, pb.jumlah, pb.harga_satuan,
                       pb.total, pb.bayar, pb.kembalian,
                       b.kode_barang, b.nama AS nama_barang, b.merk,
                       s.nama AS nama_orang, s.telepon AS telepon_orang,
                       s.alamat AS alamat_orang
                FROM pembelian pb
                JOIN masterbarang b ON b.id = pb.barang_id
                JOIN mastersupplier s ON s.id = pb.supplier_id
                WHERE pb.id = %s
            """
        else:
            raise ValueError('Jenis transaksi tidak valid')

        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(query, (transaksi_id,))
                return cur.fetchone()
        finally:
            conn.close()

    _NAMA_BULAN = (
        '', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
        'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember',
    )

    @classmethod
    def _rentang_periode(cls, periode: str, nilai_filter: str):
        if periode == 'harian':
            mulai = datetime.strptime(nilai_filter, '%Y-%m-%d')
            selesai = mulai + timedelta(days=1)
            label = f'{mulai.day:02d} {cls._NAMA_BULAN[mulai.month]} {mulai.year}'
            return mulai, selesai, label
        if periode == 'bulanan':
            mulai = datetime.strptime(nilai_filter, '%Y-%m')
            if mulai.month == 12:
                selesai = datetime(mulai.year + 1, 1, 1)
            else:
                selesai = datetime(mulai.year, mulai.month + 1, 1)
            label = f'{cls._NAMA_BULAN[mulai.month]} {mulai.year}'
            return mulai, selesai, label
        if periode == 'tahunan':
            tahun = int(nilai_filter)
            if tahun < 1900 or tahun > 2100:
                raise ValueError('Tahun laporan tidak valid')
            mulai = datetime(tahun, 1, 1)
            selesai = datetime(tahun + 1, 1, 1)
            label = f'Tahun {tahun}'
            return mulai, selesai, label
        raise ValueError('Periode laporan harus harian, bulanan, atau tahunan')

    def laporan_penjualan(self, periode: str, nilai_filter: str) -> dict:
        """Ambil ringkasan dan daftar transaksi penjualan berdasarkan periode."""
        mulai, selesai, label_periode = self._rentang_periode(periode, nilai_filter)
        query = """
            SELECT p.id, p.tanggal, b.kode_barang, b.nama AS nama_barang, b.merk,
                   pl.nama AS nama_pelanggan, p.jumlah, b.harga_beli,
                   p.harga_satuan, p.total, p.bayar, p.kembalian,
                   (p.total - (b.harga_beli * p.jumlah)) AS laba
            FROM penjualan p
            JOIN masterbarang b ON b.id = p.barang_id
            JOIN masterpelanggan pl ON pl.id = p.pelanggan_id
            WHERE p.tanggal >= %s AND p.tanggal < %s
            ORDER BY p.tanggal DESC, p.id DESC
        """
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(query, (mulai, selesai))
                rows = cur.fetchall()
        finally:
            conn.close()

        return {
            'periode': periode,
            'nilai_filter': nilai_filter,
            'label_periode': label_periode,
            'jumlah_transaksi': len(rows),
            'total_item': sum(int(r['jumlah']) for r in rows),
            'total_omzet': sum(int(r['total']) for r in rows),
            'total_modal': sum(int(r['harga_beli']) * int(r['jumlah']) for r in rows),
            'estimasi_laba': sum(int(r['laba']) for r in rows),
            'rows': rows,
        }


class UserRepository:
    """Repository untuk autentikasi dan manajemen pengguna kasir."""

    def __init__(self, db: Database):
        self.db = db

    def pastikan_tabel_dan_seed(self):
        """Pastikan tabel users tersedia dan isi akun default jika masih kosong."""
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS users (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        username VARCHAR(50) NOT NULL UNIQUE,
                        password_hash VARCHAR(255) NOT NULL,
                        nama_lengkap VARCHAR(100) NOT NULL,
                        role VARCHAR(20) NOT NULL DEFAULT 'kasir',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    ) ENGINE=InnoDB"""
                )
                cur.execute('SELECT COUNT(*) AS total FROM users')
                if int(cur.fetchone()['total']) == 0:
                    akun_default = [
                        ('admin', generate_password_hash('admin123'), 'Administrator Toko', 'admin'),
                        ('kasir', generate_password_hash('kasir123'), 'Petugas Kasir', 'kasir'),
                    ]
                    cur.executemany(
                        'INSERT INTO users (username, password_hash, nama_lengkap, role) VALUES (%s, %s, %s, %s)',
                        akun_default,
                    )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def cari_by_username(self, username: str):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT id, username, password_hash, nama_lengkap, role FROM users WHERE username=%s',
                    (username.strip(),),
                )
                return cur.fetchone()
        finally:
            conn.close()

    def cari_by_id(self, user_id: int):
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    'SELECT id, username, nama_lengkap, role FROM users WHERE id=%s',
                    (user_id,),
                )
                return cur.fetchone()
        finally:
            conn.close()

    def simpan(self, user: User, password: str) -> int:
        if len(password or '') < 6:
            raise ValueError('Password minimal 6 karakter')
        conn = self.db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    'INSERT INTO users (username, password_hash, nama_lengkap, role) VALUES (%s, %s, %s, %s)',
                    (user.username, generate_password_hash(password), user.nama_lengkap, user.role),
                )
                id_baru = cur.lastrowid
            conn.commit()
            return id_baru
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def verifikasi_login(self, username: str, password: str):
        if not username or not password:
            return None
        akun = self.cari_by_username(username)
        if akun and check_password_hash(akun['password_hash'], password):
            return {
                'id': akun['id'],
                'username': akun['username'],
                'nama_lengkap': akun['nama_lengkap'],
                'role': akun['role'],
            }
        return None
