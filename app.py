#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask Web Application để đọc và chỉnh sửa file MobileConfig
"""

import os
import plistlib
import uuid
import json
import logging
from flask import Flask, render_template, request, jsonify, send_file, session, Response
from werkzeug.utils import secure_filename
from typing import Dict, Any, Optional
import tempfile
from functools import wraps

# Import các hàm từ ReadMobileConfig
def read_mobileconfig(file_path: str) -> Optional[Dict[str, Any]]:
    """Đọc file mobileconfig với nhiều phương thức fallback"""
    if not os.path.exists(file_path):
        return None
    
    try:
        with open(file_path, 'rb') as f:
            data = f.read()
        
        # Thử parse như plist binary
        try:
            return plistlib.loads(data)
        except:
            pass
        
        # Thử parse như XML plist
        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(data)
            # Convert XML to dict (simplified)
            def xml_to_dict(element):
                result = {}
                if element.text and element.text.strip():
                    result['_text'] = element.text.strip()
                if element.attrib:
                    result['_attributes'] = element.attrib
                for child in element:
                    child_data = xml_to_dict(child)
                    if child.tag in result:
                        if not isinstance(result[child.tag], list):
                            result[child.tag] = [result[child.tag]]
                        result[child.tag].append(child_data)
                    else:
                        result[child.tag] = child_data
                if len(result) == 1 and '_text' in result:
                    return result['_text']
                return result
            
            return xml_to_dict(root)
        except:
            pass
        
        # Thử decode base64
        try:
            import base64
            decoded = base64.b64decode(data)
            try:
                return plistlib.loads(decoded)
            except:
                pass
        except:
            pass
        
        # Thử extract từ CMS signed data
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
                else:
                    # Binary plist
                    try:
                        return plistlib.loads(data[idx:])
                    except:
                        pass
        
        return None
    except Exception as e:
        print(f"Error reading file: {e}")
        import traceback
        traceback.print_exc()
        return None

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()
app.config['JSON_AS_ASCII'] = False  # Hỗ trợ tiếng Việt trong JSON
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False
# Cấu hình session
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Setup logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Decorator để đảm bảo API luôn trả về JSON
def json_response(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            result = f(*args, **kwargs)
            # Nếu đã là Response object, kiểm tra content-type
            if isinstance(result, Response):
                if result.content_type and 'application/json' not in result.content_type:
                    # Nếu không phải JSON, chuyển đổi
                    try:
                        data = result.get_data(as_text=True)
                        return jsonify({'error': f'Unexpected response: {data[:200]}'}), 500
                    except:
                        pass
                return result
            # Nếu là tuple (response, status), đảm bảo là JSON
            if isinstance(result, tuple) and len(result) == 2:
                response, status = result
                if isinstance(response, dict):
                    resp = jsonify(response)
                    resp.status_code = status
                    return resp
                return result
            # Nếu là dict, chuyển thành JSON
            if isinstance(result, dict):
                return jsonify(result)
            return result
        except Exception as e:
            logger.error(f"Error in {f.__name__}: {str(e)}", exc_info=True)
            resp = jsonify({'error': f'Lỗi server: {str(e)}'})
            resp.status_code = 500
            return resp
    return decorated_function

# Thư mục lưu file tạm
UPLOAD_FOLDER = tempfile.gettempdir()
ALLOWED_EXTENSIONS = {'mobileconfig'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def convert_to_json_serializable(obj):
    """Chuyển đổi plist data thành JSON serializable"""
    try:
        if isinstance(obj, bytes):
            return {
                '_type': 'bytes',
                '_data': obj.hex(),
                '_length': len(obj)
            }
        elif isinstance(obj, dict):
            return {str(k): convert_to_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_json_serializable(item) for item in obj]
        elif isinstance(obj, (str, int, float, bool, type(None))):
            return obj
        elif isinstance(obj, (set, tuple)):
            return [convert_to_json_serializable(item) for item in obj]
        else:
            # Thử convert sang string
            try:
                return str(obj)
            except:
                return None
    except Exception as e:
        logger.error(f"Error converting to JSON serializable: {e}")
        return None


def convert_from_json_serializable(obj):
    """Chuyển đổi JSON data về plist format"""
    if isinstance(obj, dict):
        if '_type' in obj and obj['_type'] == 'bytes':
            return bytes.fromhex(obj['_data'])
        else:
            return {k: convert_from_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_from_json_serializable(item) for item in obj]
    elif isinstance(obj, str):
        # Check if it's an ISO 8601 date string (for PayloadExpirationDate)
        if len(obj) > 10 and ('T' in obj or obj.startswith('20')):  # Rough check for date strings
            try:
                from datetime import datetime
                # Try to parse ISO 8601 date
                if 'T' in obj:
                    # ISO 8601 format: YYYY-MM-DDTHH:MM:SS
                    return datetime.fromisoformat(obj.replace('Z', '+00:00'))
            except:
                pass
        return obj
    else:
        return obj


@app.route('/')
def index():
    """Trang chủ"""
    return render_template('index.html')

@app.route('/api/test', methods=['GET'])
def test():
    """Test endpoint để kiểm tra API"""
    return jsonify({'success': True, 'message': 'API đang hoạt động'})


@app.route('/api/upload', methods=['POST'])
@json_response
def upload_file():
    """API upload file MobileConfig"""
    try:
        logger.info("Upload request received")
        if 'file' not in request.files:
            return jsonify({'error': 'Không có file được upload'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'Chưa chọn file'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'File phải có định dạng .mobileconfig'}), 400
        
        # Lưu file tạm
        filename = secure_filename(file.filename)
        temp_path = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4()}_{filename}")
        
        try:
            file.save(temp_path)
        except Exception as e:
            return jsonify({'error': f'Lỗi khi lưu file: {str(e)}'}), 500
        
        # Đọc file mobileconfig
        try:
            config = read_mobileconfig(temp_path)
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return jsonify({'error': f'Lỗi khi đọc file: {str(e)}'}), 500
        
        if not config:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return jsonify({'error': 'Không thể đọc file MobileConfig. File có thể được ký số hoặc mã hóa.'}), 400
        
        # Kiểm tra xem file có được ký số không
        file_size = os.path.getsize(temp_path)
        is_signed = False
        
        # Đọc lại file để kiểm tra CMS signature
        with open(temp_path, 'rb') as f:
            file_data = f.read()
            # Kiểm tra xem có phải CMS signed không (bắt đầu với DER encoding)
            if file_data[:1] == b'\x30' or b'-----BEGIN' in file_data[:1000]:
                is_signed = True
        
        # Lưu file gốc nếu có chữ ký để có thể download lại
        original_signed_file = None
        if is_signed:
            import shutil
            original_signed_file = os.path.join(UPLOAD_FOLDER, f"original_signed_{uuid.uuid4()}_{filename}")
            shutil.copy2(temp_path, original_signed_file)
        
        # Lưu đường dẫn file vào session
        session['temp_file'] = temp_path
        session['original_filename'] = filename
        session['original_file_size'] = file_size
        session['is_signed'] = is_signed
        if original_signed_file:
            session['original_signed_file'] = original_signed_file
        
        # Chuyển đổi sang JSON serializable
        try:
            logger.info("Converting config to JSON serializable format")
            json_config = convert_to_json_serializable(config)
            logger.info("Conversion successful")
        except Exception as e:
            logger.error(f"Error converting config: {e}", exc_info=True)
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return jsonify({'error': f'Lỗi khi chuyển đổi dữ liệu: {str(e)}'}), 500
        
        try:
            response_data = {
                'success': True,
                'config': json_config,
                'filename': filename,
                'file_info': {
                    'original_size': file_size,
                    'is_signed': is_signed,
                    'note': 'File được ký số sẽ chỉ giữ lại payload khi lưu lại' if is_signed else None
                }
            }
            logger.info("Sending response")
            return jsonify(response_data)
        except Exception as e:
            logger.error(f"Error creating JSON response: {e}", exc_info=True)
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return jsonify({'error': f'Lỗi khi tạo response: {str(e)}'}), 500
    
    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        return jsonify({'error': f'Lỗi không mong đợi: {error_msg}'}), 500


@app.route('/api/save', methods=['POST'])
@json_response
def save_file():
    """API lưu file MobileConfig đã chỉnh sửa"""
    try:
        data = request.json
        if 'config' not in data:
            return jsonify({'error': 'Thiếu dữ liệu config'}), 400
        
        # Chuyển đổi từ JSON về plist format
        config = convert_from_json_serializable(data['config'])
        
        # Tạo file tạm mới
        output_filename = data.get('filename', 'output.mobileconfig')
        temp_output = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4()}_{output_filename}")
        
        # Lưu file dưới dạng binary plist
        with open(temp_output, 'wb') as f:
            plistlib.dump(config, f, fmt=plistlib.FMT_BINARY)
        
        # Tính kích thước file output
        output_file_size = os.path.getsize(temp_output)
        original_file_size = session.get('original_file_size', 0)
        
        # Lưu đường dẫn file output vào session
        session['output_file'] = temp_output
        session['output_filename'] = output_filename
        session['output_file_size'] = output_file_size
        
        # Tính phần trăm thay đổi
        size_change_percent = 0
        if original_file_size > 0:
            size_change_percent = ((output_file_size - original_file_size) / original_file_size) * 100
        
        return jsonify({
            'success': True,
            'message': 'File đã được lưu thành công',
            'download_url': '/api/download',
            'file_size': {
                'original': original_file_size,
                'output': output_file_size,
                'change_percent': size_change_percent,
                'is_signed': session.get('is_signed', False)
            }
        })
    
    except Exception as e:
        return jsonify({'error': f'Lỗi khi lưu file: {str(e)}'}), 500


@app.route('/api/download', methods=['GET'])
def download_file():
    """API download file MobileConfig đã chỉnh sửa"""
    if 'output_file' not in session or not os.path.exists(session['output_file']):
        return jsonify({'error': 'File không tồn tại'}), 404
    
    output_file = session['output_file']
    output_filename = session.get('output_filename', 'output.mobileconfig')
    
    return send_file(
        output_file,
        as_attachment=True,
        download_name=output_filename,
        mimetype='application/x-apple-aspen-config'
    )

@app.route('/api/download-original', methods=['GET'])
def download_original():
    """API download file MobileConfig gốc (có chữ ký nếu có)"""
    # Kiểm tra file gốc có chữ ký
    if 'original_signed_file' in session and os.path.exists(session['original_signed_file']):
        original_file = session['original_signed_file']
        original_filename = session.get('original_filename', 'original.mobileconfig')
        return send_file(
            original_file,
            as_attachment=True,
            download_name=f"original_{original_filename}",
            mimetype='application/x-apple-aspen-config'
        )
    # Nếu không có file có chữ ký, trả về file gốc thường
    elif 'temp_file' in session and os.path.exists(session['temp_file']):
        temp_file = session['temp_file']
        original_filename = session.get('original_filename', 'original.mobileconfig')
        return send_file(
            temp_file,
            as_attachment=True,
            download_name=f"original_{original_filename}",
            mimetype='application/x-apple-aspen-config'
        )
    else:
        return jsonify({'error': 'File gốc không tồn tại'}), 404


@app.route('/api/generate-uuid', methods=['POST'])
@json_response
def generate_uuid():
    """API tạo UUID mới"""
    return jsonify({
        'uuid': str(uuid.uuid4()).upper()
    })


@app.route('/api/cleanup', methods=['POST'])
@json_response
def cleanup():
    """API dọn dẹp file tạm"""
    try:
        if 'temp_file' in session and os.path.exists(session['temp_file']):
            os.remove(session['temp_file'])
        if 'output_file' in session and os.path.exists(session['output_file']):
            os.remove(session['output_file'])
        session.clear()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.errorhandler(413)
def request_entity_too_large(error):
    logger.error(f"File too large: {error}")
    return jsonify({'error': 'File quá lớn. Kích thước tối đa là 16MB.'}), 413

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {error}", exc_info=True)
    return jsonify({'error': f'Lỗi server: {str(error)}'}), 500

@app.errorhandler(404)
def not_found(error):
    logger.warning(f"404 error: {error}")
    return jsonify({'error': 'Không tìm thấy trang'}), 404

@app.errorhandler(Exception)
def handle_exception(e):
    """Xử lý tất cả các exception chưa được xử lý"""
    logger.error(f"Unhandled exception: {e}", exc_info=True)
    return jsonify({'error': f'Lỗi không mong đợi: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

