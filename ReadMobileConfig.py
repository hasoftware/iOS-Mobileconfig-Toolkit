#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ReadMobileConfig.py - Đọc và hiển thị thông tin từ file .mobileconfig
File .mobileconfig là file cấu hình cho iOS/macOS, thường ở định dạng plist hoặc XML
"""

import plistlib
import xml.etree.ElementTree as ET
import base64
import sys
import os
from typing import Dict, Any, Optional, Tuple

# Xử lý encoding cho Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Thử import cryptography để xử lý CMS signed data
try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import pkcs7
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False


def extract_cms_payload(data: bytes) -> Optional[bytes]:
    """
    Thử extract payload từ CMS signed data
    
    Args:
        data: Dữ liệu binary có thể là CMS
        
    Returns:
        Payload bytes hoặc None nếu không thể extract
    """
    # File mobileconfig signed thường bắt đầu với DER encoding
    # Tìm kiếm pattern plist trong data (có thể được embed trong CMS)
    
    # Tìm kiếm magic bytes của plist: b'<?xml' hoặc b'bplist'
    plist_markers = [b'<?xml', b'<plist', b'bplist']
    
    for marker in plist_markers:
        idx = data.find(marker)
        if idx != -1:
            # Tìm phần plist từ vị trí này
            # Thử extract từ vị trí này đến cuối hoặc tìm tag đóng
            if marker.startswith(b'<'):
                # XML plist - tìm tag </plist>
                end_marker = b'</plist>'
                end_idx = data.find(end_marker, idx)
                if end_idx != -1:
                    return data[idx:end_idx + len(end_marker)]
            else:
                # Binary plist - khó hơn, thử đọc từ vị trí này
                # Binary plist có trailer ở cuối, nhưng thử parse từ đây
                try:
                    # Thử tìm phần còn lại của file
                    return data[idx:]
                except:
                    pass
    
    return None


def read_mobileconfig(file_path: str) -> Optional[Dict[str, Any]]:
    """
    Đọc file .mobileconfig và trả về dictionary chứa thông tin cấu hình
    
    Args:
        file_path: Đường dẫn đến file .mobileconfig
        
    Returns:
        Dictionary chứa thông tin cấu hình hoặc None nếu lỗi
    """
    if not os.path.exists(file_path):
        print(f"[ERROR] Loi: Khong tim thay file {file_path}")
        return None
    
    try:
        with open(file_path, 'rb') as f:
            data = f.read()
        
        print(f"[INFO] Kich thuoc file: {len(data)} bytes")
        
        # Thử parse như plist (định dạng phổ biến nhất cho mobileconfig)
        try:
            config = plistlib.loads(data)
            print("[INFO] Da doc thanh cong file plist (khong ky so)")
            return config
        except (plistlib.InvalidFileException, ValueError):
            pass
        
        # Thử parse như XML
        try:
            root = ET.fromstring(data)
            config = xml_to_dict(root)
            print("[INFO] Da doc thanh cong file XML")
            return config
        except ET.ParseError:
            pass
        
        # Thử decode base64 nếu file có vẻ được encode
        try:
            decoded = base64.b64decode(data)
            # Thử parse decoded data như plist
            try:
                config = plistlib.loads(decoded)
                print("[INFO] Da doc thanh cong file plist (base64 encoded)")
                return config
            except:
                pass
            # Thử parse decoded data như XML
            try:
                root = ET.fromstring(decoded)
                config = xml_to_dict(root)
                print("[INFO] Da doc thanh cong file XML (base64 encoded)")
                return config
            except:
                pass
        except:
            pass
        
        # Thử extract payload từ CMS signed data
        print("[INFO] Thu extract payload tu file co the duoc ky so (CMS)...")
        payload = extract_cms_payload(data)
        if payload:
            try:
                config = plistlib.loads(payload)
                print("[INFO] Da extract va doc thanh cong payload tu CMS")
                return config
            except:
                pass
            try:
                root = ET.fromstring(payload)
                config = xml_to_dict(root)
                print("[INFO] Da extract va doc thanh cong payload XML tu CMS")
                return config
            except:
                pass
        
        # Hiển thị một số thông tin về file để debug
        print(f"\n[DEBUG] 16 bytes dau tien (hex): {data[:16].hex()}")
        print(f"[DEBUG] 16 bytes dau tien (ascii): {data[:16]}")
        
        # Kiểm tra xem có phải là DER encoding không (CMS thường dùng DER)
        if data[:1] == b'\x30':  # SEQUENCE tag trong DER
            print("[INFO] File co ve la DER-encoded (co the la CMS signed data)")
            print("[INFO] De doc file duoc ky so, can thu vien cryptography hoac asn1crypto")
        
        print("\n[WARNING] Khong the parse file. File co the duoc ky so hoac ma hoa.")
        print("[INFO] File mobileconfig duoc ky so can duoc xu ly boi iOS/macOS de verify signature")
        return None
        
    except Exception as e:
        print(f"[ERROR] Loi khi doc file: {e}")
        import traceback
        traceback.print_exc()
        return None


def xml_to_dict(element: ET.Element) -> Dict[str, Any]:
    """
    Chuyển đổi XML element thành dictionary
    
    Args:
        element: XML Element
        
    Returns:
        Dictionary chứa dữ liệu XML
    """
    result = {}
    
    # Lấy text nếu có
    if element.text and element.text.strip():
        result['_text'] = element.text.strip()
    
    # Lấy attributes
    if element.attrib:
        result['_attributes'] = element.attrib
    
    # Xử lý các child elements
    for child in element:
        tag = child.tag
        child_data = xml_to_dict(child)
        
        if tag in result:
            # Nếu tag đã tồn tại, chuyển thành list
            if not isinstance(result[tag], list):
                result[tag] = [result[tag]]
            result[tag].append(child_data)
        else:
            result[tag] = child_data
    
    # Nếu chỉ có text và không có attributes/children, trả về text trực tiếp
    if len(result) == 1 and '_text' in result:
        return result['_text']
    
    return result


def format_table(headers: list, rows: list, col_widths: list = None) -> str:
    """
    Tạo bảng đẹp từ headers và rows
    
    Args:
        headers: Danh sách tiêu đề cột
        rows: Danh sách các hàng (mỗi hàng là list)
        col_widths: Độ rộng tùy chỉnh cho từng cột (None = tự động)
    
    Returns:
        Chuỗi bảng đã format
    """
    if not rows:
        return ""
    
    # Tính độ rộng cột tự động nếu không được chỉ định
    if col_widths is None:
        col_widths = [len(str(h)) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                cell_str = str(cell)
                # Giới hạn độ dài hiển thị để không quá dài
                if len(cell_str) > 80:
                    cell_str = cell_str[:77] + "..."
                if i < len(col_widths):
                    col_widths[i] = max(col_widths[i], len(cell_str))
    
    # Đảm bảo độ rộng tối thiểu
    col_widths = [max(w, 10) for w in col_widths]
    
    # Tạo đường viền trên
    top_border = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
    
    # Tạo header row
    header_row = "| " + " | ".join(str(h).ljust(col_widths[i]) for i, h in enumerate(headers)) + " |"
    
    # Tạo đường phân cách
    separator = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
    
    # Tạo các data rows
    data_rows = []
    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            cell_str = str(cell)
            # Cắt ngắn nếu quá dài
            if len(cell_str) > 80:
                cell_str = cell_str[:77] + "..."
            cells.append(cell_str.ljust(col_widths[i]))
        data_rows.append("| " + " | ".join(cells) + " |")
    
    # Kết hợp tất cả
    result = [top_border, header_row, separator]
    result.extend(data_rows)
    result.append(top_border)
    
    return "\n".join(result)


def truncate_text(text: str, max_length: int = 60) -> str:
    """Cắt ngắn text nếu quá dài"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."


def decode_encoded_field(key: str, value: Any) -> Tuple[str, Any, bool]:
    """
    Thử decode các trường được mã hóa/encode
    
    Args:
        key: Tên trường
        value: Giá trị cần decode
        
    Returns:
        Tuple (decoded_value, is_decoded, original_type)
        - decoded_value: Giá trị đã decode hoặc giá trị gốc
        - is_decoded: True nếu đã decode thành công
        - original_type: Loại dữ liệu gốc
    """
    original_type = type(value).__name__
    
    # Các trường thường được base64 encode
    encoded_fields = ['Password', 'Certificate', 'Key', 'Data', 'PayloadData', 
                     'PayloadCertificateFileName', 'PayloadContent', 'EncryptedPayloadContent',
                     'IdentityCertificateUUID', 'SigningCertificate', 'RootCertificate']
    
    # Kiểm tra nếu key chứa các từ khóa liên quan đến mã hóa
    is_encoded_field = any(keyword.lower() in key.lower() for keyword in encoded_fields)
    
    # Nếu là bytes, thử decode
    if isinstance(value, bytes):
        # Thử decode như UTF-8 text
        try:
            decoded = value.decode('utf-8')
            return decoded, True, 'bytes->text'
        except:
            pass
        
        # Thử decode base64
        try:
            decoded_bytes = base64.b64decode(value)
            # Thử decode thành text
            try:
                decoded_text = decoded_bytes.decode('utf-8')
                return f"[BASE64->TEXT] {decoded_text[:100]}...", True, 'bytes->base64->text'
            except:
                # Nếu không phải text, hiển thị hex
                hex_str = decoded_bytes[:50].hex()
                return f"[BASE64->HEX] {hex_str}... ({len(decoded_bytes)} bytes)", True, 'bytes->base64->hex'
        except:
            # Hiển thị hex của bytes gốc
            hex_str = value[:50].hex()
            return f"[HEX] {hex_str}... ({len(value)} bytes)", False, 'bytes'
    
    # Nếu là string, thử decode base64
    if isinstance(value, str) and is_encoded_field:
        # Kiểm tra xem có phải base64 không (thường dài và chỉ chứa base64 chars)
        if len(value) > 20 and all(c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=\n' for c in value):
            try:
                decoded_bytes = base64.b64decode(value)
                # Thử decode thành text
                try:
                    decoded_text = decoded_bytes.decode('utf-8')
                    return f"[DECODED] {decoded_text[:100]}...", True, 'base64->text'
                except:
                    # Nếu không phải text, hiển thị hex
                    hex_str = decoded_bytes[:50].hex()
                    return f"[BASE64->HEX] {hex_str}... ({len(decoded_bytes)} bytes)", True, 'base64->hex'
            except:
                pass
    
    return value, False, original_type


def decode_payload_recursive(data: Any, path: str = "") -> Any:
    """
    Đệ quy decode tất cả các trường được mã hóa trong payload
    
    Args:
        data: Dữ liệu cần decode (dict, list, hoặc giá trị đơn)
        path: Đường dẫn hiện tại (để debug)
        
    Returns:
        Dữ liệu đã được decode
    """
    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            decoded_value, is_decoded, orig_type = decode_encoded_field(key, value)
            if is_decoded:
                # Lưu cả giá trị gốc và đã decode
                result[key] = decoded_value
                result[f"{key}_original"] = value
                result[f"{key}_decoded"] = True
            else:
                # Đệ quy với giá trị
                result[key] = decode_payload_recursive(value, f"{path}.{key}")
        return result
    elif isinstance(data, list):
        return [decode_payload_recursive(item, f"{path}[{i}]") for i, item in enumerate(data)]
    else:
        decoded_value, is_decoded, orig_type = decode_encoded_field("", data)
        return decoded_value if is_decoded else data


def print_config_info(config: Dict[str, Any], indent: int = 0) -> None:
    """
    In thông tin cấu hình một cách có định dạng (dự phòng)
    
    Args:
        config: Dictionary chứa thông tin cấu hình
        indent: Số lượng spaces để indent
    """
    prefix = "  " * indent
    
    for key, value in config.items():
        if isinstance(value, dict):
            print(f"{prefix}[DIR] {key}:")
            print_config_info(value, indent + 1)
        elif isinstance(value, list):
            print(f"{prefix}[LIST] {key} (danh sach {len(value)} muc):")
            for i, item in enumerate(value, 1):
                print(f"{prefix}  [{i}]")
                if isinstance(item, dict):
                    print_config_info(item, indent + 2)
                else:
                    print(f"{prefix}    {item}")
        elif isinstance(value, bytes):
            print(f"{prefix}[BINARY] {key}: <Du lieu binary ({len(value)} bytes)>")
        else:
            print(f"{prefix}[FILE] {key}: {value}")


def check_encoded_fields(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Kiểm tra và đếm các trường được mã hóa/encode trong config
    
    Args:
        config: Dictionary chứa thông tin cấu hình
        
    Returns:
        Dictionary chứa thống kê về các trường được mã hóa
    """
    stats = {
        'total_encoded': 0,
        'base64_encoded': 0,
        'binary_data': 0,
        'encrypted_fields': []
    }
    
    def check_recursive(data: Any, path: str = ""):
        if isinstance(data, dict):
            for key, value in data.items():
                if key.endswith('_original') or key.endswith('_decoded'):
                    continue
                current_path = f"{path}.{key}" if path else key
                
                if isinstance(value, bytes):
                    stats['binary_data'] += 1
                    stats['encrypted_fields'].append({
                        'path': current_path,
                        'type': 'bytes',
                        'size': len(value)
                    })
                elif isinstance(value, str):
                    # Kiểm tra base64
                    if len(value) > 20 and all(c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=\n' for c in value[:100]):
                        # Các trường thường được encode
                        encoded_keywords = ['Password', 'Certificate', 'Key', 'Data', 'Encrypted']
                        if any(kw.lower() in key.lower() for kw in encoded_keywords):
                            stats['base64_encoded'] += 1
                            stats['encrypted_fields'].append({
                                'path': current_path,
                                'type': 'base64_string',
                                'size': len(value)
                            })
                
                # Đệ quy
                if isinstance(value, (dict, list)):
                    check_recursive(value, current_path)
        elif isinstance(data, list):
            for i, item in enumerate(data):
                check_recursive(item, f"{path}[{i}]")
    
    check_recursive(config)
    stats['total_encoded'] = stats['base64_encoded'] + stats['binary_data']
    
    return stats


def display_summary(config: Dict[str, Any]) -> None:
    """
    Hiển thị tóm tắt thông tin quan trọng từ file mobileconfig dạng bảng
    
    Args:
        config: Dictionary chứa thông tin cấu hình
    """
    # Kiểm tra các trường được mã hóa
    encoding_stats = check_encoded_fields(config)
    
    print("\n" + "="*80)
    print("THONG TIN CO BAN".center(80))
    print("="*80)
    
    # Hiển thị thông tin về giải mã
    if encoding_stats['total_encoded'] > 0:
        print("\n[GIAI MA] Script da phat hien va xu ly cac truong duoc ma hoa:")
        print(f"  - Tong so truong duoc ma hoa: {encoding_stats['total_encoded']}")
        print(f"  - Base64 encoded: {encoding_stats['base64_encoded']}")
        print(f"  - Binary data: {encoding_stats['binary_data']}")
        if encoding_stats['encrypted_fields']:
            print(f"  - Cac truong: {', '.join([f['path'] for f in encoding_stats['encrypted_fields'][:5]])}")
            if len(encoding_stats['encrypted_fields']) > 5:
                print(f"    ... va {len(encoding_stats['encrypted_fields']) - 5} truong khac")
    else:
        print("\n[GIAI MA] Khong phat hien truong nao duoc ma hoa trong file nay.")
    
    print()
    
    # Tạo bảng thông tin cơ bản
    basic_info = []
    basic_info.append(["Thuoc tinh", "Gia tri"])
    basic_info.append(["-" * 20, "-" * 50])
    
    if 'PayloadDisplayName' in config:
        basic_info.append(["Ten hien thi", truncate_text(str(config['PayloadDisplayName']), 50)])
    
    if 'PayloadDescription' in config:
        desc = str(config['PayloadDescription']).replace('\n', ' ').strip()
        basic_info.append(["Mo ta", truncate_text(desc, 50)])
    
    if 'PayloadIdentifier' in config:
        basic_info.append(["Payload Identifier", truncate_text(str(config['PayloadIdentifier']), 50)])
    
    if 'PayloadUUID' in config:
        basic_info.append(["Payload UUID", str(config['PayloadUUID'])])
    
    if 'PayloadVersion' in config:
        basic_info.append(["Phien ban", str(config['PayloadVersion'])])
    
    if 'PayloadType' in config:
        basic_info.append(["Loai Payload", str(config['PayloadType'])])
    
    if 'PayloadOrganization' in config:
        basic_info.append(["To chuc", truncate_text(str(config['PayloadOrganization']), 50)])
    
    # In bảng thông tin cơ bản
    if len(basic_info) > 2:  # Có ít nhất 1 dòng dữ liệu (ngoài header và separator)
        headers = basic_info[0]
        rows = basic_info[2:]  # Bỏ qua header và separator
        print(format_table(headers, rows, [25, 55]))
    
    # Danh sách các payloads
    if 'PayloadContent' in config:
        payloads = config['PayloadContent']
        if isinstance(payloads, list) and len(payloads) > 0:
            print("\n" + "="*80)
            print(f"DANH SACH PAYLOADS ({len(payloads)} payloads)".center(80))
            print("="*80)
            
            # Tạo bảng payloads
            payload_headers = ["STT", "Loai Payload", "Ten", "Identifier", "UUID"]
            payload_rows = []
            
            for i, payload in enumerate(payloads, 1):
                if isinstance(payload, dict):
                    row = [
                        str(i),
                        truncate_text(payload.get('PayloadType', 'N/A'), 30),
                        truncate_text(payload.get('PayloadDisplayName', 'N/A'), 25),
                        truncate_text(payload.get('PayloadIdentifier', 'N/A'), 30),
                        payload.get('PayloadUUID', 'N/A')
                    ]
                    payload_rows.append(row)
            
            if payload_rows:
                print(format_table(payload_headers, payload_rows, [5, 32, 27, 32, 37]))
    
    print("\n" + "="*80)


def display_payload_details(config: Dict[str, Any]) -> None:
    """
    Hiển thị chi tiết các payloads dạng bảng
    
    Args:
        config: Dictionary chứa thông tin cấu hình
    """
    if 'PayloadContent' not in config:
        return
    
    payloads = config['PayloadContent']
    if not isinstance(payloads, list) or len(payloads) == 0:
        return
    
    print("\n" + "="*80)
    print("CHI TIET CAC PAYLOADS".center(80))
    print("="*80)
    
    for idx, payload in enumerate(payloads, 1):
        if not isinstance(payload, dict):
            continue
        
        print(f"\n--- PAYLOAD {idx}: {payload.get('PayloadDisplayName', 'Unknown')} ---")
        
        # Thông tin cơ bản của payload
        payload_basic = []
        payload_basic.append(["Thuoc tinh", "Gia tri"])
        payload_basic.append(["-" * 25, "-" * 50])
        
        for key in ['PayloadType', 'PayloadDisplayName', 'PayloadIdentifier', 
                   'PayloadUUID', 'PayloadVersion', 'PayloadOrganization']:
            if key in payload:
                payload_basic.append([key, truncate_text(str(payload[key]), 50)])
        
        if len(payload_basic) > 2:
            headers = payload_basic[0]
            rows = payload_basic[2:]
            print(format_table(headers, rows, [27, 53]))
        
        # Xử lý các loại payload đặc biệt
        if 'DNSSettings' in payload:
            dns = payload['DNSSettings']
            print("\n  [DNS Settings]")
            dns_info = []
            dns_info.append(["Thuoc tinh", "Gia tri"])
            dns_info.append(["-" * 20, "-" * 55])
            
            if 'DNSProtocol' in dns:
                dns_info.append(["DNS Protocol", str(dns['DNSProtocol'])])
            if 'ServerURL' in dns:
                dns_info.append(["Server URL", str(dns['ServerURL'])])
            if 'SupplementalMatchDomains' in dns:
                domains = dns['SupplementalMatchDomains']
                if isinstance(domains, list):
                    dns_info.append(["So luong domains", str(len(domains))])
                    print(format_table(dns_info[0], dns_info[2:], [22, 58]))
                    
                    # Hiển thị danh sách domains
                    if len(domains) > 0:
                        print("\n  [Danh sach Domains]")
                        domain_rows = [[str(i+1), str(domain)] for i, domain in enumerate(domains)]
                        print(format_table(["STT", "Domain"], domain_rows, [5, 75]))
                else:
                    dns_info.append(["SupplementalMatchDomains", str(domains)])
                    print(format_table(dns_info[0], dns_info[2:], [22, 58]))
            else:
                if len(dns_info) > 2:
                    print(format_table(dns_info[0], dns_info[2:], [22, 58]))
        
        # Các cấu hình khác
        other_keys = [k for k in payload.keys() 
                     if k not in ['PayloadType', 'PayloadDisplayName', 'PayloadIdentifier',
                                'PayloadUUID', 'PayloadVersion', 'PayloadOrganization', 'DNSSettings']
                     and not k.endswith('_original') and not k.endswith('_decoded')]
        
        if other_keys:
            print(f"\n  [Cac cau hinh khac]")
            other_info = []
            other_info.append(["Thuoc tinh", "Gia tri", "Trang thai"])
            other_info.append(["-" * 25, "-" * 45, "-" * 15])
            
            for key in other_keys:
                value = payload[key]
                decoded_value, is_decoded, orig_type = decode_encoded_field(key, value)
                
                status = ""
                if is_decoded:
                    status = "[DA GIAI MA]"
                elif isinstance(value, bytes):
                    status = "[BINARY]"
                elif isinstance(value, str) and len(value) > 50:
                    # Có thể là base64
                    if all(c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=\n' for c in value[:100]):
                        status = "[CO THE BASE64]"
                
                display_value = decoded_value if is_decoded else value
                
                if isinstance(display_value, (str, int, float, bool)):
                    other_info.append([key, truncate_text(str(display_value), 45), status])
                elif isinstance(display_value, list):
                    other_info.append([key, f"List ({len(display_value)} items)", status])
                elif isinstance(display_value, dict):
                    other_info.append([key, f"Dict ({len(display_value)} keys)", status])
                else:
                    other_info.append([key, str(type(display_value).__name__), status])
            
            if len(other_info) > 2:
                print(format_table(other_info[0], other_info[2:], [27, 47, 17]))
            
            # Hiển thị chi tiết các trường đã được giải mã
            decoded_fields = [k for k in other_keys 
                            if isinstance(payload.get(k), (bytes, str)) and 
                            (isinstance(payload[k], bytes) or 
                             (isinstance(payload[k], str) and len(payload[k]) > 50))]
            
            if decoded_fields:
                print(f"\n  [Chi tiet cac truong duoc giai ma]")
                decoded_info = []
                decoded_info.append(["Truong", "Kich thuoc", "Loai", "Gia tri (100 ky tu dau)"])
                decoded_info.append(["-" * 20, "-" * 12, "-" * 15, "-" * 50])
                
                for key in decoded_fields:
                    value = payload[key]
                    decoded_value, is_decoded, orig_type = decode_encoded_field(key, value)
                    
                    if isinstance(value, bytes):
                        size = f"{len(value)} bytes"
                        value_preview = value[:100].hex() if not is_decoded else str(decoded_value)[:100]
                    elif isinstance(value, str):
                        size = f"{len(value)} chars"
                        value_preview = value[:100] if not is_decoded else str(decoded_value)[:100]
                    else:
                        size = "N/A"
                        value_preview = str(value)[:100]
                    
                    decoded_info.append([
                        key,
                        size,
                        orig_type,
                        truncate_text(value_preview, 50)
                    ])
                
                if len(decoded_info) > 2:
                    print(format_table(decoded_info[0], decoded_info[2:], [22, 14, 17, 52]))


def main():
    """Hàm chính"""
    if len(sys.argv) < 2:
        print("Cach su dung: python ReadMobileConfig.py <duong_dan_file.mobileconfig>")
        print("\nVi du: python ReadMobileConfig.py test.mobileconfig")
        sys.exit(1)
    
    file_path = sys.argv[1]
    
    print(f"[INFO] Dang doc file: {file_path}\n")
    
    config = read_mobileconfig(file_path)
    
    if config:
        # Hiển thị tóm tắt dạng bảng
        display_summary(config)
        
        # Hiển thị chi tiết payloads dạng bảng
        display_payload_details(config)
        
        print("\n" + "="*80)
    else:
        print("\n[ERROR] Khong the doc thong tin tu file.")
        sys.exit(1)


if __name__ == "__main__":
    main()

