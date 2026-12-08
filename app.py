"""Controller Flask. Semua query master/riwayat diserahkan ke repository."""
import io
import os
import secrets
from datetime import date
from urllib.parse import urlparse
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from dotenv import load_dotenv
from pymysql.err import IntegrityError
from database import Database
from models import Barang, Pelanggan, Supplier
from pdf_service import PdfService
from repositories import (
    BarangRepository,
    LaporanRepository,
    PelangganRepository,
    SupplierRepository,
    UserRepository,
)
from services import TransaksiService

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'khusus-lokal-ganti-dengan-kunci-acak')
db = Database()
barang_repo = BarangRepository(db)
pelanggan_repo = PelangganRepository(db)
supplier_repo = SupplierRepository(db)
laporan_repo = LaporanRepository(db)
user_repo = UserRepository(db)
transaksi = TransaksiService(db)
pdf_service = PdfService()

_tabel_user_siap = False


def _pastikan_tabel_user():
    global _tabel_user_siap
    if not _tabel_user_siap:
        user_repo.pastikan_tabel_dan_seed()
        _tabel_user_siap = True


def _pengguna_aktif():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return {
        'id': user_id,
        'username': session.get('username', ''),
        'nama_lengkap': session.get('nama_lengkap', ''),
        'role': session.get('role', 'kasir'),
    }


def _url_aman(target: str) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.netloc and not parsed.scheme and target.startswith('/')


@app.before_request
def periksa_keamanan():
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)

    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        token = request.form.get('_csrf_token', '')
        if not secrets.compare_digest(token, session['_csrf_token']):
            abort(400, description='Token formulir tidak valid. Muat ulang halaman.')

    endpoint_bebas = {'login', 'static'}
    if request.endpoint not in endpoint_bebas and not _pengguna_aktif():
        tujuan = request.full_path.rstrip('?') if request.query_string else request.path
        return redirect(url_for('login', next=tujuan))


@app.context_processor
def helper_template():
    return {
        'csrf_token': lambda: session['_csrf_token'],
        'current_user': _pengguna_aktif(),
    }


@app.route('/login', methods=['GET', 'POST'])
def login():
    if _pengguna_aktif():
        return redirect(url_for('index'))

    _pastikan_tabel_user()
    next_url = request.args.get('next', '') or request.form.get('next', '')

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = user_repo.verifikasi_login(username, password)
        if user:
            csrf_lama = session.get('_csrf_token')
            session.clear()
            session['_csrf_token'] = csrf_lama or secrets.token_hex(32)
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['nama_lengkap'] = user['nama_lengkap']
            session['role'] = user['role']
            flash(f"Selamat datang, {user['nama_lengkap']}.", 'success')
            if _url_aman(next_url):
                return redirect(next_url)
            return redirect(url_for('index'))
        flash('Username atau password salah.', 'danger')

    return render_template('login.html', next_url=next_url)


@app.post('/logout')
def logout():
    csrf_lama = session.get('_csrf_token')
    session.clear()
    session['_csrf_token'] = csrf_lama or secrets.token_hex(32)
    flash('Anda telah keluar dari sesi kasir.', 'success')
    return redirect(url_for('login'))


def buat_barang(form):
    return Barang(
        form['kode_barang'].strip(),
        form['nama'].strip(),
        form['merk'].strip(),
        int(form['harga_beli']),
        int(form['harga_jual']),
        int(form['stok']),
    )


def buat_kontak(form, model):
    return model(
        form.get('nama', '').strip(),
        form.get('telepon', '').strip(),
        form.get('alamat', '').strip(),
    )


@app.get('/')
def index():
    return render_template('index.html', **laporan_repo.dashboard())


@app.route('/masterbarang', methods=['GET', 'POST'])
def masterbarang():
    if request.method == 'POST':
        try:
            barang_repo.simpan(buat_barang(request.form))
            flash('Barang berhasil ditambahkan', 'success')
        except (ValueError, IntegrityError, KeyError) as error:
            flash(f'Gagal menambah barang: {error}', 'danger')
        return redirect(url_for('masterbarang'))
    return render_template('barang.html', barang=barang_repo.semua())


@app.post('/masterbarang/<int:id_barang>/ubah')
def ubah_barang(id_barang):
    try:
        barang_repo.ubah(id_barang, buat_barang(request.form))
        flash('Barang berhasil diperbarui', 'success')
    except (ValueError, IntegrityError, KeyError) as error:
        flash(f'Gagal mengubah barang: {error}', 'danger')
    return redirect(url_for('masterbarang'))


@app.post('/masterbarang/<int:id_barang>/hapus')
def hapus_barang(id_barang):
    try:
        barang_repo.hapus(id_barang)
        flash('Barang berhasil dihapus', 'success')
    except (ValueError, IntegrityError) as error:
        flash(f'Gagal menghapus barang: {error}', 'danger')
    return redirect(url_for('masterbarang'))


KONTAK = {
    'pelanggan': (pelanggan_repo, Pelanggan),
    'supplier': (supplier_repo, Supplier),
}


def halaman_kontak(jenis):
    repo, model = KONTAK[jenis]
    if request.method == 'POST':
        try:
            repo.simpan(buat_kontak(request.form, model))
            flash(f'{jenis.title()} berhasil ditambahkan', 'success')
        except (ValueError, IntegrityError, KeyError) as error:
            flash(f'Gagal menambah {jenis}: {error}', 'danger')
        return redirect(url_for(f'master{jenis}'))
    return render_template('kontak.html', data=repo.semua(), label=jenis)


@app.route('/masterpelanggan', methods=['GET', 'POST'])
def masterpelanggan():
    return halaman_kontak('pelanggan')


@app.route('/mastersupplier', methods=['GET', 'POST'])
def mastersupplier():
    return halaman_kontak('supplier')


@app.post('/master<jenis>/<int:id_kontak>/ubah')
def ubah_kontak(jenis, id_kontak):
    if jenis not in KONTAK:
        abort(404)
    repo, model = KONTAK[jenis]
    try:
        repo.ubah(id_kontak, buat_kontak(request.form, model))
        flash(f'{jenis.title()} berhasil diperbarui', 'success')
    except (ValueError, IntegrityError) as error:
        flash(f'Gagal mengubah {jenis}: {error}', 'danger')
    return redirect(url_for(f'master{jenis}'))


@app.post('/master<jenis>/<int:id_kontak>/hapus')
def hapus_kontak(jenis, id_kontak):
    if jenis not in KONTAK:
        abort(404)
    repo, _ = KONTAK[jenis]
    try:
        repo.hapus(id_kontak)
        flash(f'{jenis.title()} berhasil dihapus', 'success')
    except IntegrityError:
        flash(f'{jenis.title()} masih dipakai dalam transaksi dan tidak dapat dihapus', 'danger')
    except ValueError as error:
        flash(str(error), 'danger')
    return redirect(url_for(f'master{jenis}'))


@app.route('/transaksi/<jenis>', methods=['GET', 'POST'])
def transaksi_page(jenis):
    if jenis not in ('pembelian', 'penjualan'):
        abort(404)
    if request.method == 'POST':
        try:
            hasil = getattr(transaksi, jenis)(
                int(request.form['orang_id']),
                int(request.form['barang_id']),
                int(request.form['jumlah']),
                int(request.form['bayar']),
            )
            session['last_kwitansi'] = {'jenis': jenis, 'id': hasil['id']}
            flash(
                f"Transaksi #{hasil['id']} berhasil. Total Rp {hasil['total']:,}, Kembalian Rp {hasil['kembalian']:,}",
                'success',
            )
        except (ValueError, IntegrityError, KeyError) as error:
            flash(f'Gagal transaksi: {error}', 'danger')
        return redirect(url_for('transaksi_page', jenis=jenis))

    last_kwitansi = session.pop('last_kwitansi', None)
    if last_kwitansi and last_kwitansi.get('jenis') != jenis:
        last_kwitansi = None

    repo_orang = pelanggan_repo if jenis == 'penjualan' else supplier_repo
    return render_template(
        'transaksi.html',
        jenis=jenis,
        orang=repo_orang.semua(),
        barang=barang_repo.semua(),
        riwayat=laporan_repo.riwayat(jenis),
        last_kwitansi=last_kwitansi,
    )


@app.get('/transaksi/<jenis>/<int:transaksi_id>/kwitansi')
def kwitansi_pdf(jenis, transaksi_id):
    if jenis not in ('pembelian', 'penjualan'):
        abort(404)
    data = laporan_repo.detail_transaksi(jenis, transaksi_id)
    if data is None:
        abort(404, description='Data transaksi tidak ditemukan.')

    petugas = (_pengguna_aktif() or {}).get('nama_lengkap') or 'Petugas Kasir'
    pdf_bytes = pdf_service.buat_kwitansi_pdf(jenis, data, nama_petugas=petugas)
    nama_file = f"kwitansi_{jenis}_{transaksi_id:05d}.pdf"
    as_attachment = request.args.get('download') == '1'
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=as_attachment,
        download_name=nama_file,
    )


def _ambil_parameter_laporan(args):
    hari_ini = date.today()
    periode = args.get('periode', 'harian')
    if periode not in ('harian', 'bulanan', 'tahunan'):
        periode = 'harian'

    tanggal_val = args.get('tanggal') or hari_ini.strftime('%Y-%m-%d')
    bulan_val = args.get('bulan') or hari_ini.strftime('%Y-%m')
    tahun_val = args.get('tahun') or hari_ini.strftime('%Y')

    if periode == 'harian':
        nilai_filter = tanggal_val
    elif periode == 'bulanan':
        nilai_filter = bulan_val
    else:
        nilai_filter = tahun_val

    return periode, nilai_filter, tanggal_val, bulan_val, tahun_val


@app.get('/laporan/penjualan')
def laporan_penjualan():
    periode, nilai_filter, tanggal_val, bulan_val, tahun_val = _ambil_parameter_laporan(request.args)
    try:
        laporan = laporan_repo.laporan_penjualan(periode, nilai_filter)
    except ValueError as error:
        flash(f'Filter laporan tidak valid: {error}', 'danger')
        hari_ini = date.today()
        periode = 'harian'
        tanggal_val = hari_ini.strftime('%Y-%m-%d')
        laporan = laporan_repo.laporan_penjualan('harian', tanggal_val)

    return render_template(
        'laporan_penjualan.html',
        laporan=laporan,
        periode=periode,
        tanggal_val=tanggal_val,
        bulan_val=bulan_val,
        tahun_val=tahun_val,
    )


@app.get('/laporan/penjualan/pdf')
def laporan_penjualan_pdf():
    periode, nilai_filter, _, _, _ = _ambil_parameter_laporan(request.args)
    try:
        laporan = laporan_repo.laporan_penjualan(periode, nilai_filter)
    except ValueError:
        abort(400, description='Parameter periode atau tanggal laporan tidak valid.')

    petugas = (_pengguna_aktif() or {}).get('nama_lengkap') or 'Petugas Kasir'
    pdf_bytes = pdf_service.buat_laporan_penjualan_pdf(laporan, nama_petugas=petugas)
    nama_file = f"laporan_penjualan_{periode}_{nilai_filter}.pdf"
    as_attachment = request.args.get('download', '1') == '1'
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=as_attachment,
        download_name=nama_file,
    )


if __name__ == '__main__':
    app.run(debug=os.getenv('FLASK_DEBUG', '0') == '1')
