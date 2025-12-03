# iOS MobileConfig Toolkit

Bộ công cụ Python để đọc và chỉnh sửa file MobileConfig cho iOS/macOS. Bao gồm web application với giao diện chuyên nghiệp và các công cụ CLI.

## Các công cụ

### 1. Web Application (app.py)

Website để đọc, chỉnh sửa và xuất file MobileConfig với giao diện chuyên nghiệp.

**Cách sử dụng:**

```bash
pip install -r requirements.txt
python app.py
```

Sau đó mở trình duyệt: `http://localhost:5000`

**Tính năng:**

- Upload file MobileConfig (kéo thả hoặc chọn file)
- Form Editor: Chỉnh sửa từng trường riêng lẻ
- JSON Editor: Chỉnh sửa trực tiếp JSON
- Đặt hạn sử dụng (PayloadExpirationDate)
- Đặt ngày tự động xóa (PayloadRemovalDate)
- Tạo UUID mới
- So sánh kích thước file gốc và file export
- Tải xuống file gốc (có chữ ký) hoặc file đã chỉnh sửa

### 2. ReadMobileConfig.py

Đọc và hiển thị thông tin từ file `.mobileconfig` dạng bảng dễ đọc.

**Cách sử dụng:**

```bash
python ReadMobileConfig.py <file.mobileconfig>
```

**Tính năng:**

- Đọc file mobileconfig (plist, XML, base64, CMS signed)
- Tự động giải mã các trường được mã hóa (base64, binary)
- Hiển thị thông tin dạng bảng đẹp mắt
- Hiển thị chi tiết các payloads và DNS settings

### 3. EditMobileConfig.py

Chỉnh sửa nội dung file `.mobileconfig` với menu tương tác.

**Cách sử dụng:**

```bash
python EditMobileConfig.py <file_input.mobileconfig> [file_output.mobileconfig]
```

**Tính năng:**

- Chỉnh sửa thông tin cơ bản (tên, mô tả, identifier, organization, version)
- Chỉnh sửa các payloads
- Chỉnh sửa DNS Settings (protocol, server URL)
- Thêm/Xóa/Sửa danh sách domains
- Tạo lại UUID cho config và payloads
- Lưu file mới (file mới sẽ không được ký số)

**Ví dụ:**

```bash
# Chỉnh sửa và lưu vào file mới
python EditMobileConfig.py test.mobileconfig output.mobileconfig

# Chỉnh sửa và tự động tạo tên file mới
python EditMobileConfig.py test.mobileconfig
```

## Menu chỉnh sửa

Khi chạy `EditMobileConfig.py`, bạn sẽ thấy menu:

```
MENU CHINH SUA MOBILECONFIG
============================================================

1. Chinh sua thong tin co ban
2. Chinh sua Payload
3. Tao lai UUID
4. Xem thong tin hien tai
5. Luu file
0. Thoat
```

### Chỉnh sửa thông tin cơ bản

- Tên hiển thị (PayloadDisplayName)
- Mô tả (PayloadDescription)
- Payload Identifier
- Tổ chức (PayloadOrganization)
- Phiên bản (PayloadVersion)

### Chỉnh sửa Payload

- Chọn payload cần sửa từ danh sách
- Sửa tên hiển thị
- Sửa DNS Settings (Protocol, Server URL)
- Thêm/Xóa/Sửa danh sách domains

## Ký số MobileConfig

Để MobileConfig hiển thị "Đã xác minh" khi cài đặt, bạn cần ký số file trên macOS:

```bash
chmod +x sign_mobileconfig.sh
./sign_mobileconfig.sh input.mobileconfig signed.mobileconfig
```

**Lưu ý:** File sau khi chỉnh sửa sẽ không còn chữ ký số. Bạn cần ký lại sau khi chỉnh sửa.

## Lưu ý quan trọng

1. **File được ký số**: File mobileconfig được ký số (CMS signed) sẽ được extract payload để chỉnh sửa. File mới được lưu sẽ **KHÔNG được ký số**. Để ký số lại, bạn cần sử dụng script `sign_mobileconfig.sh` trên macOS.

2. **Giữ lại chữ ký**: Không thể giữ nguyên chữ ký số khi chỉnh sửa vì chữ ký là hash mã hóa của dữ liệu gốc. Khi chỉnh sửa, bạn có thể tải xuống file gốc (có chữ ký) hoặc ký lại file đã chỉnh sửa.

3. **Backup**: Luôn backup file gốc trước khi chỉnh sửa!

4. **UUID**: Khi chỉnh sửa, bạn có thể tạo lại UUID để đảm bảo tính duy nhất.

5. **Định dạng**: File mới được lưu dưới dạng binary plist (định dạng chuẩn cho mobileconfig).

## Yêu cầu

- Python 3.6+
- Flask (cho web application)
- Thư viện chuẩn: `plistlib`, `uuid`, `base64`

## Ví dụ sử dụng

### Đọc file mobileconfig:

```bash
python ReadMobileConfig.py test.mobileconfig
```

### Chỉnh sửa file:

```bash
python EditMobileConfig.py test.mobileconfig
```

Sau đó làm theo hướng dẫn trong menu để chỉnh sửa các phần bạn muốn.
