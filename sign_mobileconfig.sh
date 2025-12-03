#!/bin/bash
# Script để ký số file MobileConfig trên macOS
# Yêu cầu: macOS với Xcode Command Line Tools hoặc Apple Developer Certificate

if [ "$#" -lt 2 ]; then
    echo "Cách sử dụng: $0 <input.mobileconfig> <output.mobileconfig> [certificate_name]"
    echo ""
    echo "Ví dụ:"
    echo "  $0 input.mobileconfig signed.mobileconfig"
    echo "  $0 input.mobileconfig signed.mobileconfig \"Developer ID Application: Your Name\""
    echo ""
    echo "Để xem danh sách certificates có sẵn:"
    echo "  security find-identity -v -p codesigning"
    exit 1
fi

INPUT_FILE="$1"
OUTPUT_FILE="$2"
CERT_NAME="${3:-}"

if [ ! -f "$INPUT_FILE" ]; then
    echo "Lỗi: Không tìm thấy file $INPUT_FILE"
    exit 1
fi

# Nếu không chỉ định certificate, tìm certificate đầu tiên
if [ -z "$CERT_NAME" ]; then
    echo "Đang tìm certificate để ký số..."
    CERT_NAME=$(security find-identity -v -p codesigning | grep "Developer ID" | head -1 | sed 's/.*"\(.*\)".*/\1/')
    
    if [ -z "$CERT_NAME" ]; then
        CERT_NAME=$(security find-identity -v -p codesigning | grep "Apple Development" | head -1 | sed 's/.*"\(.*\)".*/\1/')
    fi
    
    if [ -z "$CERT_NAME" ]; then
        echo "Lỗi: Không tìm thấy certificate để ký số"
        echo ""
        echo "Để xem danh sách certificates:"
        echo "  security find-identity -v -p codesigning"
        echo ""
        echo "Sau đó chạy lại với tên certificate:"
        echo "  $0 $INPUT_FILE $OUTPUT_FILE \"Tên Certificate\""
        exit 1
    fi
    
    echo "Sử dụng certificate: $CERT_NAME"
fi

# Ký số file MobileConfig
echo "Đang ký số file..."
security cms -S -N "$CERT_NAME" -i "$INPUT_FILE" -o "$OUTPUT_FILE"

if [ $? -eq 0 ]; then
    echo "✓ Đã ký số thành công: $OUTPUT_FILE"
    echo ""
    echo "Kiểm tra chữ ký:"
    security cms -D -i "$OUTPUT_FILE" > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "✓ File đã được ký số đúng cách"
    else
        echo "⚠ Cảnh báo: Có thể có vấn đề với chữ ký"
    fi
else
    echo "✗ Lỗi khi ký số file"
    exit 1
fi

