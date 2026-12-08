# InfraGuard demo site

เว็บตัวอย่างสำหรับสาธิต **InfraGuard AI** บน GitHub: Ghost (เว็บ + หลังบ้าน CMS) กับ MySQL
ทุก pull request ที่แก้ `docker-compose.yml` ต้องผ่าน InfraGuard และให้คนอนุมัติใน LINE ก่อน merge

```
เปิด PR → GitHub Actions ส่งไฟล์ให้ InfraGuard → สแกนกฎ + AI → Flex เข้ากลุ่ม LINE
       → Reviewer ตัดสินใน LIFF → check "InfraGuard AI" เขียว/แดง → merge ได้เมื่อเขียว
```

InfraGuard ไม่ merge และไม่ deploy เอง การ deploy เป็นหน้าที่ของทีม

## ตั้งค่าครั้งแรก

1. **สร้าง CI token** — InfraGuard → หน้าจัดการ → Projects → การ์ด project → **GitHub Actions (CI token)** → สร้าง
   (ระบบแสดง token ครั้งเดียว คัดลอกไปใส่ข้อ 2 ทันที ห้ามส่งในแชต)
2. **GitHub → Settings → Secrets and variables → Actions**
   - Secrets → New repository secret: `INFRAGUARD_TOKEN` = token จากข้อ 1
   - Variables → New repository variable: `INFRAGUARD_URL` = `https://infra-guard-ai.uat-system.com`
3. **บังคับให้ต้องผ่านก่อน merge** (Settings → Branches → Add rule สำหรับ `main`)
   - Require status checks to pass → เลือก `InfraGuard AI`
   - หมายเหตุ: repo private บนบัญชีฟรีตั้ง branch protection ไม่ได้ (ต้อง GitHub Pro / Team หรือทำ repo เป็น public)
     ถ้าตั้งไม่ได้ check ยังขึ้นเขียว/แดงบน PR ตามปกติ แค่ไม่บังคับ

## เปิดเว็บ staging (ครั้งเดียว บน server)

```bash
cp .env.example .env      # ใส่ GHOST_URL และรหัสผ่านแบบสุ่ม
docker compose up -d
```

เข้าหลังบ้านที่ `<GHOST_URL>/ghost` สร้างบัญชีผู้ดูแล แล้วแก้ข้อความ/รูปของหน้าแรกได้เลย

## ลำดับสาธิตบนเวที (~5 นาที)

| # | ทำอะไร | สิ่งที่ผู้ชมเห็น |
|---|---|---|
| 1 | สร้าง branch แล้วแทน `docker-compose.yml` ด้วย `demo/bad-compose.yml` → เปิด PR | check **InfraGuard AI** เริ่มทำงาน |
| 2 | รอ ~10 วินาที | Flex สีแดง **BLOCKED** เข้ากลุ่ม LINE (ฝังรหัสผ่าน, เปิด port 3306, ใช้ `latest`) · check แดง merge ไม่ได้ |
| 3 | เปิดหน้ารีวิวจากปุ่มใน Flex | ผลตรวจตามกฎ + คำแนะนำ AI ภาษาไทย |
| 4 | ใน PR เดิม แทน `docker-compose.yml` ด้วย `demo/fixed-compose.yml` (commit ใหม่) | revision 2 → Flex **พร้อมให้อนุมัติ** · check เดิมถูกแทนที่ |
| 5 | Reviewer กดอนุมัติใน LINE | การ์ดผลการพิจารณาเข้ากลุ่ม · check **เขียว** |
| 6 | merge PR | ทีม deploy ตามขั้นตอนเดิม (InfraGuard ไม่ deploy เอง) |

**สำคัญ:** ไฟล์ที่แก้ในขั้น 4 ต้องต่างจาก `main` (`fixed-compose.yml` อัปเกรด Ghost ไว้แล้ว) ถ้าแก้กลับเป็นไฟล์เดิมเป๊ะ PR จะไม่มีการเปลี่ยนแปลง workflow จะไม่รันและไม่มีแจ้งใน LINE

ถ้า check หมดเวลารอ (40 นาที) ให้อนุมัติใน LINE แล้วกด **Re-run job** ระบบจะไม่สร้าง Change ซ้ำ

## ไฟล์

| ไฟล์ | หน้าที่ |
|---|---|
| `docker-compose.yml` | เว็บจริง (ผ่านกฎ → READY_FOR_APPROVAL) |
| `demo/bad-compose.yml` | ตัวอย่างที่ผิดโดยตั้งใจ สำหรับสาธิต BLOCKED (รหัสผ่านเป็นค่าปลอม) |
| `demo/fixed-compose.yml` | ฉบับแก้ของขั้น 4: ถูกตามกฎ + อัปเกรด Ghost (→ READY_FOR_APPROVAL) |
| `ROLLBACK.md` | Rollback Plan ที่ส่งไปพร้อม Change |
| `.github/workflows/infraguard-gate.yml` | workflow ที่ทำงานเมื่อ PR แก้ compose |
| `.github/scripts/infraguard_gate.py` | ส่งไฟล์และรอผลการตัดสิน (Python standard library) |
