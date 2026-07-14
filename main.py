import os
import sqlite3
import flet as ft
import datetime
import platform
from fpdf import FPDF

# ==========================================
# 1. FUNGSI LOGIKA DATABASE (SQLITE)
# ==========================================
def init_database():
    conn = sqlite3.connect("warung_rizky.db")
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS barang (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            harga INTEGER NOT NULL,
            stok INTEGER NOT NULL
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT NOT NULL,
            total INTEGER NOT NULL,
            kasir TEXT NOT NULL
        )
    """)
    
    cursor.execute("SELECT COUNT(*) FROM barang")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO barang (nama, harga, stok) VALUES ('Beras 1kg', 15000, 20)")
        cursor.execute("INSERT INTO barang (nama, harga, stok) VALUES ('Minyak Goreng 1L', 18000, 15)")
        cursor.execute("INSERT INTO barang (nama, harga, stok) VALUES ('Gula Pasir 1kg', 16000, 10)")
        conn.commit()
    conn.close()

def ambil_semua_barang():
    conn = sqlite3.connect("warung_rizky.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, nama, harga, stok FROM barang")
    semua_data = cursor.fetchall()
    conn.close()
    return semua_data

def tambah_barang_ke_db(nama, harga, stok):
    conn = sqlite3.connect("warung_rizky.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO barang (nama, harga, stok) VALUES (?, ?, ?)", (nama, harga, stok))
    conn.commit()
    conn.close()

def hapus_barang_dari_db(id_barang):
    conn = sqlite3.connect("warung_rizky.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM barang WHERE id = ?", (id_barang,))
    conn.commit()
    conn.close()

def kurangi_stok_db(keranjang_belanja):
    conn = sqlite3.connect("warung_rizky.db")
    cursor = conn.cursor()
    for item in keranjang_belanja:
        cursor.execute("UPDATE barang SET stok = stok - ? WHERE id = ?", (item['qty'], item['id']))
    conn.commit()
    conn.close()

def catat_transaksi_baru(tanggal, total, kasir):
    conn = sqlite3.connect("warung_rizky.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO transaksi (tanggal, total, kasir) VALUES (?, ?, ?)", (tanggal, total, kasir))
    transaksi_id = cursor.lastrowid 
    conn.commit()
    conn.close()
    return transaksi_id

def ambil_riwayat_transaksi(filter_waktu="Semua"):
    conn = sqlite3.connect("warung_rizky.db")
    cursor = conn.cursor()
    
    waktu_sekarang = datetime.datetime.now()
    
    if filter_waktu == "Hari Ini":
        # Mengambil format Tahun-Bulan-Hari saja (contoh: 2026-07-10)
        hari_ini = waktu_sekarang.strftime("%Y-%m-%d")
        cursor.execute("SELECT id, tanggal, total, kasir FROM transaksi WHERE tanggal LIKE ? ORDER BY id DESC", (f"{hari_ini}%",))
    elif filter_waktu == "Bulan Ini":
        # Mengambil format Tahun-Bulan saja (contoh: 2026-07)
        bulan_ini = waktu_sekarang.strftime("%Y-%m")
        cursor.execute("SELECT id, tanggal, total, kasir FROM transaksi WHERE tanggal LIKE ? ORDER BY id DESC", (f"{bulan_ini}%",))
    else:
        # Tampilkan semua
        cursor.execute("SELECT id, tanggal, total, kasir FROM transaksi ORDER BY id DESC")
        
    data = cursor.fetchall()
    conn.close()
    return data

# ==========================================
# 2. ANTARMUKA APLIKASI (FLET UI)
# ==========================================
def main(page: ft.Page):
    page.title = "Aplikasi Warung Rizky"
    page.scroll = ft.ScrollMode.AUTO
    
    # Variabel status sesi
    kasir_aktif = ""
    akun_kasir = {
        "Ema": "123",
        "warungkasir": "123",
        "Rafiq": "123"
    }

    # ------------------------------------------
    # TAMPILAN HALAMAN UTAMA KASIR
    # ------------------------------------------
    def buka_menu_utama():
        page.clean()
        page.vertical_alignment = ft.MainAxisAlignment.START
        page.horizontal_alignment = ft.CrossAxisAlignment.START
        
        keranjang = [] 
        tampilan_keranjang = ft.Column()
        teks_total = ft.Text("Total: Rp 0", size=24, weight=ft.FontWeight.BOLD)
        teks_status = ft.Text("", color="green", weight=ft.FontWeight.BOLD)

        def muat_ulang_keranjang():
            tampilan_keranjang.controls.clear()
            total = 0
            for item in keranjang:
                subtotal = item['harga'] * item['qty']
                total += subtotal
                tampilan_keranjang.controls.append(
                    ft.Text(f"{item['nama']} (x{item['qty']}) = Rp {subtotal:,}".replace(",", "."))
                )
            teks_total.value = f"Total: Rp {total:,}".replace(",", ".")
            page.update()

        def tambah_ke_keranjang(id_b, nama, harga):
            teks_status.value = "" 
            for item in keranjang:
                if item['id'] == id_b:
                    item['qty'] += 1
                    muat_ulang_keranjang()
                    return
            keranjang.append({"id": id_b, "nama": nama, "harga": harga, "qty": 1})
            muat_ulang_keranjang()

        def bayar_klik(e):
            if len(keranjang) > 0:
                # 1. Hitung Total & Waktu
                total_belanja = sum(item['harga'] * item['qty'] for item in keranjang)
                waktu_sekarang = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                # 2. Simpan Riwayat ke Database & Kurangi Stok
                kurangi_stok_db(keranjang)
                tx_id = catat_transaksi_baru(waktu_sekarang, total_belanja, kasir_aktif)
                
                # 3. DESAIN STRUK (.pdf)
                nama_file_struk = f"struk_TX{tx_id}.pdf"
                
                pdf = FPDF(format=(80, 150))
                pdf.add_page()
                pdf.set_font("Arial", size=9) 

                pdf.cell(0, 4, "WARUNG RIZKY", align="C")
                pdf.ln(5)
                pdf.cell(0, 4, "===================================", align="C")
                pdf.ln(5)
                pdf.cell(0, 4, f"No Struk : TX{tx_id}")
                pdf.ln(4)
                pdf.cell(0, 4, f"Tanggal  : {waktu_sekarang}")
                pdf.ln(4)
                pdf.cell(0, 4, f"Kasir    : {kasir_aktif}")
                pdf.ln(4)
                pdf.cell(0, 4, "-----------------------------------", align="C")
                pdf.ln(5)

                for item in keranjang:
                    sub = item['harga'] * item['qty']
                    pdf.cell(0, 4, f"{item['nama']}")
                    pdf.ln(4)
                    pdf.cell(0, 4, f"  {item['qty']} x Rp {item['harga']:,} = Rp {sub:,}".replace(",", "."))
                    pdf.ln(5)

                pdf.cell(0, 4, "-----------------------------------", align="C")
                pdf.ln(5)
                pdf.set_font("Arial", style="B", size=10)
                pdf.cell(0, 4, f"TOTAL: Rp {total_belanja:,}".replace(",", "."))
                pdf.ln(6)
                pdf.set_font("Arial", size=9)
                pdf.cell(0, 4, "===================================", align="C")
                pdf.ln(5)
                pdf.cell(0, 4, "Terima Kasih Atas Kunjungan Anda", align="C")

                # --- 4. SIMPAN OTOMATIS (AUTO-SAVE) ---
                if platform.system() == "Windows":
                    # Masuk ke folder Downloads di Laptop
                    folder_download = os.path.join(os.path.expanduser("~"), "Downloads")
                else:
                    # Masuk ke folder Download bawaan Android
                    folder_download = "/storage/emulated/0/Download"
                
                # Rakit rute lengkap
                path_simpan = os.path.join(folder_download, nama_file_struk)

                try:
                    pdf.output(path_simpan)
                    teks_status.value = f"✔ Struk tersimpan di: {path_simpan}"
                    
                    # Buka otomatis hanya jika di Windows
                    if platform.system() == "Windows":
                        os.startfile(path_simpan)
                except Exception as err:
                    teks_status.value = f"❌ Gagal menyimpan: {err}"

                # 5. Reset & Refresh Tampilan
                keranjang.clear()
                muat_ulang_keranjang()
                muat_ulang_tabel()
                muat_ulang_riwayat()
                page.update()

        def muat_ulang_tabel():
            data_dari_db = ambil_semua_barang()
            baris_tabel.clear() 
            for barang in data_dari_db:
                id_b, nama, harga, stok = barang 
                baris_tabel.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(nama)),                               
                            ft.DataCell(ft.Text(f"Rp {harga:,}".replace(",", "."))),   
                            ft.DataCell(ft.Text(str(stok))),
                            ft.DataCell(
                                ft.Row([
                                    ft.ElevatedButton(
                                        content=ft.Text("Hapus"), color="red",
                                        on_click=lambda e, idx=id_b: hapus_klik(idx)
                                    ),
                                    ft.ElevatedButton(
                                        content=ft.Text("+ Keranjang"), color="blue",
                                        on_click=lambda e, idx=id_b, n=nama, h=harga: tambah_ke_keranjang(idx, n, h)
                                    )
                                ])
                            ),                          
                        ]
                    )
                )
            page.update()

        def hapus_klik(id_target):
            hapus_barang_dari_db(id_target) 
            muat_ulang_tabel() 

        # --- FITUR BARU: Dropdown Filter Waktu ---
        filter_dropdown = ft.Dropdown(
            label="Filter Waktu",
            options=[
                ft.dropdown.Option("Semua"),
                ft.dropdown.Option("Hari Ini"),
                ft.dropdown.Option("Bulan Ini"),
            ],
            value="Semua",
            width=200,
            on_select=lambda e: muat_ulang_riwayat()
        )
        teks_total_riwayat = ft.Text("Total Pendapatan: Rp 0", size=18, weight=ft.FontWeight.BOLD, color="#2196F3")

        def muat_ulang_riwayat():
            filter_terpilih = filter_dropdown.value
            data_riwayat = ambil_riwayat_transaksi(filter_terpilih)
            
            baris_riwayat.clear()
            total_pendapatan = 0 # 1. Siapkan penampung kalkulator
            
            for tx in data_riwayat:
                total_pendapatan += tx[2] # 2. Tambahkan nominal belanja ke kalkulator
                
                baris_riwayat.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(f"TX{tx[0]}")),
                            ft.DataCell(ft.Text(tx[1])),
                            ft.DataCell(ft.Text(f"Rp {tx[2]:,}".replace(",", "."))),
                            ft.DataCell(ft.Text(tx[3])),
                        ]
                    )
                )
            
            # 3. Perbarui teks total di layar setelah selesai menghitung
            teks_total_riwayat.value = f"Total Pendapatan: Rp {total_pendapatan:,}".replace(",", ".")
            page.update()

        baris_tabel = []
        tabel_barang = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Nama Barang", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Harga", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Stok", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Aksi", weight=ft.FontWeight.BOLD)),
            ],
            rows=baris_tabel,
        )
        muat_ulang_tabel()

        baris_riwayat = []
        tabel_riwayat = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID Transaksi", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Waktu", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Total Belanja", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Kasir", weight=ft.FontWeight.BOLD)),
            ],
            rows=baris_riwayat,
        )
        muat_ulang_riwayat()

        input_nama = ft.TextField(label="Nama Barang", width=200)
        input_harga = ft.TextField(label="Harga (Rp)", width=150, keyboard_type=ft.KeyboardType.NUMBER)
        input_stok = ft.TextField(label="Stok", width=100, keyboard_type=ft.KeyboardType.NUMBER)
        
        def simpan_klik(e):
            if input_nama.value != "" and input_harga.value != "" and input_stok.value != "":
                tambah_barang_ke_db(input_nama.value, int(input_harga.value), int(input_stok.value))
                input_nama.value = ""
                input_harga.value = ""
                input_stok.value = ""
                muat_ulang_tabel()
        
        tombol_simpan = ft.ElevatedButton(content=ft.Text("Simpan Barang"), on_click=simpan_klik)

        bagian_kiri = ft.Column([
            ft.Text("Data Stok Barang:", size=16, weight=ft.FontWeight.W_500),
            ft.Container(content=tabel_barang, margin=10),
            ft.Divider(),
            ft.Text("Tambah Barang Baru:", size=16, weight=ft.FontWeight.W_500),
            ft.Row([input_nama, input_harga, input_stok]),
            tombol_simpan
        ], expand=2) 

        bagian_kanan = ft.Column([
            ft.Text("🛒 Keranjang Kasir", size=20, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            tampilan_keranjang,
            ft.Divider(),
            teks_total,
            ft.ElevatedButton(content=ft.Text("Bayar Sekarang"), color="green", on_click=bayar_klik, width=200),
            teks_status
        ], expand=1) 

        def logout_klik(e):
            tampilkan_halaman_login()

        page.add(
            # 1. BAGIAN PALING ATAS (HEADER & LOGOUT)
            ft.Row([
                ft.Column([
                    ft.Text("Daftar Barang & Transaksi", size=30, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Kasir Aktif: {kasir_aktif}", color="green", size=16)
                ]),
                ft.ElevatedButton(content=ft.Text("Logout / Keluar"), color="orange", on_click=logout_klik)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Divider(), 
            
            # 2. BAGIAN TENGAH (TABEL BARANG & KERANJANG KASIR)
            ft.Row([bagian_kiri, bagian_kanan], vertical_alignment=ft.CrossAxisAlignment.START),
            ft.Divider(),
            
            # 3. BAGIAN BAWAH (TEKS RIWAYAT, TOTAL PENDAPATAN, & DROPDOWN)
            ft.Row([
                ft.Text("📜 Riwayat Transaksi Penjualan:", size=20, weight=ft.FontWeight.BOLD),
                
                # Menggabungkan teks total dan dropdown secara horizontal
                ft.Row(
                    [teks_total_riwayat, filter_dropdown], 
                    spacing=20, 
                    vertical_alignment=ft.CrossAxisAlignment.CENTER
                )
                
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            
            # 4. TABEL DATA RIWAYAT
            ft.Container(content=tabel_riwayat, margin=10)
        )
        page.update()

    # ------------------------------------------
    # TAMPILAN HALAMAN LOGIN
    # ------------------------------------------
    def tampilkan_halaman_login():
        page.clean()
        page.vertical_alignment = ft.MainAxisAlignment.CENTER
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        gambar_logo = ft.Image(
            src="icon.png", 
            width=150,
            height=150,
            fit="contain", 
        )
        
        input_user = ft.TextField(label="Nama Kasir", width=300)
        input_pass = ft.TextField(label="Password", width=300, password=True, can_reveal_password=True)
        teks_error = ft.Text("", color="red")
        
        def proses_login(e):
            nonlocal kasir_aktif
            user = input_user.value.strip()
            password = input_pass.value
            
            if user in akun_kasir and akun_kasir[user] == password:
                kasir_aktif = user
                buka_menu_utama() 
            else:
                teks_error.value = "Username atau Password salah! (Hint: Password = 123)"
                page.update()
                
        tombol_login = ft.ElevatedButton(content=ft.Text("Masuk ke Sistem Kasir"), on_click=proses_login, width=300)
        
        page.add(
            gambar_logo, 
            ft.Text("SISTEM KASIR WARUNG RIZKY", size=26, weight=ft.FontWeight.BOLD),
            ft.Text("Silakan login", size=14, color="grey"),
            ft.Container(height=10),
            input_user,
            input_pass,
            teks_error,
            ft.Container(height=10),
            tombol_login
        )
        page.update()

    tampilkan_halaman_login()

# ==========================================
# 3. EKSEKUSI UTAMA
# ==========================================
init_database()
ft.run(main, assets_dir="assets")