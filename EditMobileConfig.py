#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EditMobileConfig.py - Chỉnh sửa file .mobileconfig
Cho phép sửa đổi các thông tin trong file mobileconfig và lưu lại
"""

import plistlib
import sys
import os
import uuid
from typing import Dict, Any, Optional

# Import hàm đọc từ ReadMobileConfig
try:
    from ReadMobileConfig import read_mobileconfig, extract_cms_payload
except ImportError:
    # Nếu không import được, định nghĩa lại hàm cần thiết
    def read_mobileconfig(file_path: str) -> Optional[Dict[str, Any]]:
        if not os.path.exists(file_path):
            print(f"[ERROR] Loi: Khong tim thay file {file_path}")
            return None
        try:
            with open(file_path, 'rb') as f:
                data = f.read()
            # Thử parse như plist
            try:
                return plistlib.loads(data)
            except:
                pass
            # Thử extract từ CMS
            plist_markers = [b'<?xml', b'<plist', b'bplist']
            for marker in plist_markers:
                idx = data.find(marker)
                if idx != -1:
                    if marker.startswith(b'<'):
                        end_marker = b'</plist>'
                        end_idx = data.find(end_marker, idx)
                        if end_idx != -1:
                            payload = data[idx:end_idx + len(end_marker)]
                            try:
                                return plistlib.loads(payload)
                            except:
                                pass
            return None
        except Exception as e:
            print(f"[ERROR] Loi khi doc file: {e}")
            return None

# Xử lý encoding cho Windows console
# Không wrap stdout/stderr để tránh lỗi "I/O operation on closed file"
# Chỉ sử dụng print với encoding mặc định


def save_mobileconfig(config: Dict[str, Any], output_path: str) -> bool:
    """
    Lưu config ra file mobileconfig mới
    
    Args:
        config: Dictionary chứa thông tin cấu hình
        output_path: Đường dẫn file output
        
    Returns:
        True nếu thành công, False nếu lỗi
    """
    try:
        # Lưu dưới dạng binary plist (định dạng chuẩn cho mobileconfig)
        with open(output_path, 'wb') as f:
            plistlib.dump(config, f, fmt=plistlib.FMT_BINARY)
        print(f"\n[SUCCESS] Da luu file thanh cong: {output_path}")
        return True
    except Exception as e:
        print(f"\n[ERROR] Loi khi luu file: {e}")
        return False


def edit_basic_info(config: Dict[str, Any]) -> None:
    """Chỉnh sửa thông tin cơ bản của config"""
    print("\n" + "="*60)
    print("CHINH SUA THONG TIN CO BAN")
    print("="*60)
    
    fields = {
        '1': ('PayloadDisplayName', 'Ten hien thi'),
        '2': ('PayloadDescription', 'Mo ta'),
        '3': ('PayloadIdentifier', 'Payload Identifier'),
        '4': ('PayloadOrganization', 'To chuc'),
        '5': ('PayloadVersion', 'Phien ban')
    }
    
    print("\nCac truong co the chinh sua:")
    for key, (field, desc) in fields.items():
        current = config.get(field, 'Chua co')
        print(f"  {key}. {desc}: {current}")
    print("  0. Quay lai")
    
    choice = input("\nChon truong can sua (0-5): ").strip()
    
    if choice == '0':
        return
    
    if choice in fields:
        field_name, field_desc = fields[choice]
        current_value = config.get(field_name, '')
        print(f"\nGia tri hien tai: {current_value}")
        new_value = input(f"Nhap gia tri moi cho '{field_desc}' (Enter de bo qua): ").strip()
        
        if new_value:
            if field_name == 'PayloadVersion':
                try:
                    config[field_name] = int(new_value)
                except ValueError:
                    print("[ERROR] Phien ban phai la so nguyen!")
                    return
            else:
                config[field_name] = new_value
            print(f"[SUCCESS] Da cap nhat {field_desc}: {new_value}")
        else:
            print("[INFO] Khong co thay doi")
    else:
        print("[ERROR] Lua chon khong hop le!")


def edit_payload(config: Dict[str, Any]) -> None:
    """Chỉnh sửa payload"""
    if 'PayloadContent' not in config:
        print("[WARNING] Khong co payload nao trong config!")
        return
    
    payloads = config['PayloadContent']
    if not isinstance(payloads, list) or len(payloads) == 0:
        print("[WARNING] Khong co payload nao trong config!")
        return
    
    print("\n" + "="*60)
    print("CHINH SUA PAYLOAD")
    print("="*60)
    
    print("\nDanh sach payloads:")
    for i, payload in enumerate(payloads, 1):
        name = payload.get('PayloadDisplayName', 'Unknown')
        ptype = payload.get('PayloadType', 'Unknown')
        print(f"  {i}. {name} ({ptype})")
    print("  0. Quay lai")
    
    try:
        choice = int(input("\nChon payload can sua (0-{}): ".format(len(payloads))).strip())
    except ValueError:
        print("[ERROR] Vui long nhap so!")
        return
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(payloads):
        payload = payloads[choice - 1]
        edit_payload_details(payload)
    else:
        print("[ERROR] Lua chon khong hop le!")


def edit_payload_details(payload: Dict[str, Any]) -> None:
    """Chỉnh sửa chi tiết một payload"""
    print("\n" + "-"*60)
    print(f"Chinh sua: {payload.get('PayloadDisplayName', 'Unknown')}")
    print("-"*60)
    
    while True:
        print("\nCac tuy chon:")
        print("  1. Sua ten hien thi")
        print("  2. Sua DNS Settings")
        print("  3. Sua danh sach Domains")
        print("  4. Xem thong tin chi tiet")
        print("  0. Quay lai")
        
        choice = input("\nChon (0-4): ").strip()
        
        if choice == '0':
            break
        elif choice == '1':
            current = payload.get('PayloadDisplayName', '')
            print(f"\nTen hien tai: {current}")
            new_name = input("Ten moi: ").strip()
            if new_name:
                payload['PayloadDisplayName'] = new_name
                print("[SUCCESS] Da cap nhat ten!")
        elif choice == '2':
            edit_dns_settings(payload)
        elif choice == '3':
            edit_domains(payload)
        elif choice == '4':
            print("\nThong tin chi tiet:")
            for key, value in payload.items():
                if isinstance(value, (str, int, float, bool)):
                    print(f"  {key}: {value}")
                elif isinstance(value, list):
                    print(f"  {key}: List ({len(value)} items)")
                elif isinstance(value, dict):
                    print(f"  {key}: Dict ({len(value)} keys)")
        else:
            print("[ERROR] Lua chon khong hop le!")


def edit_dns_settings(payload: Dict[str, Any]) -> None:
    """Chỉnh sửa DNS Settings"""
    if 'DNSSettings' not in payload:
        print("[WARNING] Payload nay khong co DNS Settings!")
        return
    
    dns = payload['DNSSettings']
    print("\n" + "-"*60)
    print("CHINH SUA DNS SETTINGS")
    print("-"*60)
    
    print("\nCac truong hien tai:")
    if 'DNSProtocol' in dns:
        print(f"  DNS Protocol: {dns['DNSProtocol']}")
    if 'ServerURL' in dns:
        print(f"  Server URL: {dns['ServerURL']}")
    
    print("\n1. Sua DNS Protocol")
    print("2. Sua Server URL")
    print("0. Quay lai")
    
    choice = input("\nChon (0-2): ").strip()
    
    if choice == '1':
        current = dns.get('DNSProtocol', '')
        print(f"\nProtocol hien tai: {current}")
        new_protocol = input("Protocol moi (HTTPS/TLS/HTTPS): ").strip()
        if new_protocol:
            dns['DNSProtocol'] = new_protocol
            print("[SUCCESS] Da cap nhat DNS Protocol!")
    elif choice == '2':
        current = dns.get('ServerURL', '')
        print(f"\nServer URL hien tai: {current}")
        new_url = input("Server URL moi: ").strip()
        if new_url:
            dns['ServerURL'] = new_url
            print("[SUCCESS] Da cap nhat Server URL!")


def edit_domains(payload: Dict[str, Any]) -> None:
    """Chỉnh sửa danh sách domains"""
    if 'DNSSettings' not in payload:
        print("[WARNING] Payload nay khong co DNS Settings!")
        return
    
    dns = payload['DNSSettings']
    
    if 'SupplementalMatchDomains' not in dns:
        dns['SupplementalMatchDomains'] = []
    
    domains = dns['SupplementalMatchDomains']
    if not isinstance(domains, list):
        domains = [domains] if domains else []
        dns['SupplementalMatchDomains'] = domains
    
    print("\n" + "-"*60)
    print("CHINH SUA DANH SACH DOMAINS")
    print("-"*60)
    
    while True:
        print(f"\nDanh sach domains hien tai ({len(domains)} domains):")
        for i, domain in enumerate(domains, 1):
            print(f"  {i}. {domain}")
        
        print("\n1. Them domain")
        print("2. Xoa domain")
        print("3. Sua domain")
        print("0. Quay lai")
        
        choice = input("\nChon (0-3): ").strip()
        
        if choice == '0':
            break
        elif choice == '1':
            new_domain = input("Nhap domain moi: ").strip()
            if new_domain and new_domain not in domains:
                domains.append(new_domain)
                print(f"[SUCCESS] Da them domain: {new_domain}")
            elif new_domain in domains:
                print("[WARNING] Domain da ton tai!")
        elif choice == '2':
            if len(domains) == 0:
                print("[WARNING] Khong co domain nao de xoa!")
                continue
            try:
                idx = int(input(f"Chon so thu tu domain can xoa (1-{len(domains)}): ").strip())
                if 1 <= idx <= len(domains):
                    removed = domains.pop(idx - 1)
                    print(f"[SUCCESS] Da xoa domain: {removed}")
                else:
                    print("[ERROR] So thu tu khong hop le!")
            except ValueError:
                print("[ERROR] Vui long nhap so!")
        elif choice == '3':
            if len(domains) == 0:
                print("[WARNING] Khong co domain nao de sua!")
                continue
            try:
                idx = int(input(f"Chon so thu tu domain can sua (1-{len(domains)}): ").strip())
                if 1 <= idx <= len(domains):
                    current = domains[idx - 1]
                    print(f"Domain hien tai: {current}")
                    new_domain = input("Domain moi: ").strip()
                    if new_domain:
                        domains[idx - 1] = new_domain
                        print(f"[SUCCESS] Da cap nhat domain!")
                else:
                    print("[ERROR] So thu tu khong hop le!")
            except ValueError:
                print("[ERROR] Vui long nhap so!")
        else:
            print("[ERROR] Lua chon khong hop le!")


def generate_new_uuid() -> str:
    """Tạo UUID mới"""
    return str(uuid.uuid4()).upper()


def regenerate_uuids(config: Dict[str, Any]) -> None:
    """Tạo lại UUID cho config và tất cả payloads"""
    print("\n[WARNING] Ban co chac muon tao lai UUID? (y/n): ", end='')
    confirm = input().strip().lower()
    
    if confirm != 'y':
        print("[INFO] Da huy!")
        return
    
    # Tạo UUID mới cho config chính
    old_uuid = config.get('PayloadUUID', '')
    new_uuid = generate_new_uuid()
    config['PayloadUUID'] = new_uuid
    print(f"[SUCCESS] Da tao UUID moi cho config: {old_uuid} -> {new_uuid}")
    
    # Tạo UUID mới cho các payloads
    if 'PayloadContent' in config:
        payloads = config['PayloadContent']
        if isinstance(payloads, list):
            for payload in payloads:
                if isinstance(payload, dict) and 'PayloadUUID' in payload:
                    old_payload_uuid = payload['PayloadUUID']
                    new_payload_uuid = generate_new_uuid()
                    payload['PayloadUUID'] = new_payload_uuid
                    print(f"[SUCCESS] Da tao UUID moi cho payload: {old_payload_uuid} -> {new_payload_uuid}")


def main():
    """Hàm chính"""
    if len(sys.argv) < 2:
        print("Cach su dung: python EditMobileConfig.py <duong_dan_file.mobileconfig> [output_file]")
        print("\nVi du:")
        print("  python EditMobileConfig.py test.mobileconfig")
        print("  python EditMobileConfig.py test.mobileconfig output.mobileconfig")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    if not os.path.exists(input_file):
        print(f"[ERROR] Khong tim thay file: {input_file}")
        sys.exit(1)
    
    print(f"[INFO] Dang doc file: {input_file}\n")
    
    config = read_mobileconfig(input_file)
    
    if not config:
        print("[ERROR] Khong the doc file mobileconfig!")
        sys.exit(1)
    
    print("[SUCCESS] Da doc file thanh cong!\n")
    
    # Nếu có output file được chỉ định, tự động lưu và thoát
    if output_file:
        print(f"[INFO] Tu dong luu file: {output_file}")
        if save_mobileconfig(config, output_file):
            print(f"[INFO] File da duoc luu: {output_file}")
            print("[NOTE] File moi khong duoc ky so. Neu can ky so, su dung macOS/iOS tools.")
        return
    
    # Menu chính (chế độ tương tác)
    while True:
        print("\n" + "="*60)
        print("MENU CHINH SUA MOBILECONFIG")
        print("="*60)
        print("\n1. Chinh sua thong tin co ban")
        print("2. Chinh sua Payload")
        print("3. Tao lai UUID")
        print("4. Xem thong tin hien tai")
        print("5. Luu file")
        print("0. Thoat")
        
        try:
            choice = input("\nChon chuc nang (0-5): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n[INFO] Thoat chuong trinh!")
            break
        
        if choice == '0':
            print("\n[INFO] Thoat chuong trinh!")
            break
        elif choice == '1':
            edit_basic_info(config)
        elif choice == '2':
            edit_payload(config)
        elif choice == '3':
            regenerate_uuids(config)
        elif choice == '4':
            print("\nThong tin hien tai:")
            print(f"  Ten: {config.get('PayloadDisplayName', 'N/A')}")
            print(f"  Identifier: {config.get('PayloadIdentifier', 'N/A')}")
            print(f"  UUID: {config.get('PayloadUUID', 'N/A')}")
            if 'PayloadContent' in config:
                payloads = config['PayloadContent']
                if isinstance(payloads, list):
                    print(f"  So luong Payloads: {len(payloads)}")
        elif choice == '5':
            if output_file is None:
                output_file = input("\nNhap ten file output (Enter de luu vao file goc): ").strip()
                if not output_file:
                    # Tạo tên file backup
                    base_name = os.path.splitext(input_file)[0]
                    output_file = f"{base_name}_edited.mobileconfig"
            
            if save_mobileconfig(config, output_file):
                print(f"\n[INFO] File da duoc luu: {output_file}")
                print("[NOTE] File moi khong duoc ky so. Neu can ky so, su dung macOS/iOS tools.")
        else:
            print("[ERROR] Lua chon khong hop le!")


if __name__ == "__main__":
    main()

