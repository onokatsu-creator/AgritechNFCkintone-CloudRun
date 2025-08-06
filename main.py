from flask import Flask, render_template, request, jsonify
import os
import requests
import uuid
from datetime import datetime, timezone, timedelta

app = Flask(__name__)


# Kintoneへのファイルアップロード処理を関数として独立
def upload_file_to_kintone(file_storage, kintone_domain, api_token):
    if not file_storage or file_storage.filename == '':
        return None, None
    file_upload_url = f"https://{kintone_domain}/k/v1/file.json"
    headers = {'X-Cybozu-API-Token': api_token}
    filename = f"{uuid.uuid4()}_{file_storage.filename}"
    files = {'file': (filename, file_storage.stream, file_storage.mimetype)}
    try:
        upload_response = requests.post(file_upload_url,
                                        headers=headers,
                                        files=files)
        upload_response.raise_for_status()
        file_key = upload_response.json().get('fileKey')
        return file_key, None
    except requests.exceptions.RequestException as e:
        print(
            f"Kintone File Upload Error: {e.response.text if e.response else e}"
        )
        return None, "Kintoneへのファイルアップロードに失敗しました。"


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/clock-in')
def clock_in():
    return render_template('clock_in.html')


@app.route('/record-attendance', methods=['POST'])
def record_attendance():

    kintone_domain = os.environ.get('KINTONE_DOMAIN')
    user_master_app_id = os.environ.get('KINTONE_USER_MASTER_APP_ID')
    user_master_api_token = os.environ.get('KINTONE_USER_MASTER_API_TOKEN')
    attendance_app_id = os.environ.get('KINTONE_ATTENDANCE_APP_ID')
    attendance_api_token = os.environ.get('KINTONE_ATTENDANCE_API_TOKEN')
    if not all([
            kintone_domain, user_master_app_id, user_master_api_token,
            attendance_app_id, attendance_api_token
    ]):
        return jsonify({
            'success': False,
            'message': 'サーバーに必要なKintone設定がありません。'
        }), 500
    data = request.get_json()
    worker_id = data.get('worker_id')
    if not worker_id:
        return jsonify({'success': False, 'message': '作業者IDがありません。'}), 400
    try:
        lookup_url = f"https://{kintone_domain}/k/v1/records.json"
        lookup_headers = {'X-Cybozu-API-Token': user_master_api_token}
        lookup_query = f'userid_master = "{worker_id}"'
        lookup_params = {
            'app': user_master_app_id,
            'query': lookup_query,
            'fields': ['username_master']
        }
        lookup_response = requests.get(lookup_url,
                                       headers=lookup_headers,
                                       params=lookup_params)
        lookup_response.raise_for_status()
        records = lookup_response.json().get('records', [])
        if not records:
            return jsonify({
                'success': False,
                'message': f'ID「{worker_id}」の作業者が見つかりません。'
            }), 404
        worker_name = records[0].get('username_master', {}).get('value')
    except requests.exceptions.RequestException as e:
        print(
            f"User Master Lookup Error: {e.response.text if e.response else e}"
        )
        return jsonify({
            'success': False,
            'message': 'ユーザーマスタの検索に失敗しました。'
        }), 500
    try:
        jst = timezone(timedelta(hours=+9), 'JST')
        now_jst = datetime.now(jst).isoformat()
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        accuracy = data.get('accuracy')
        map_link_url = f"https://www.google.com/maps?q={latitude},{longitude}" if latitude and longitude else ""
        record_payload_data = {
            'worker_id': {
                'value': worker_id
            },
            'worker_name': {
                'value': worker_name
            },
            'clock_in_time': {
                'value': now_jst
            },
            'latitude': {
                'value': latitude
            },
            'longitude': {
                'value': longitude
            },
            'location_accuracy': {
                'value': accuracy
            },
            'map_link': {
                'value': map_link_url
            }
        }
        record_to_send = {
            k: v
            for k, v in record_payload_data.items()
            if v.get('value') is not None
        }
        record_payload = {'app': attendance_app_id, 'record': record_to_send}
        record_url = f"https://{kintone_domain}/k/v1/record.json"
        record_headers = {
            'X-Cybozu-API-Token': attendance_api_token,
            'Content-Type': 'application/json'
        }
        record_response = requests.post(record_url,
                                        json=record_payload,
                                        headers=record_headers)
        record_response.raise_for_status()
        return jsonify({
            'success': True,
            'message': '出勤を記録しました。',
            'worker_name': worker_name
        })
    except requests.exceptions.RequestException as e:
        print(
            f"Attendance Record Error: {e.response.text if e.response else e}")
        return jsonify({'success': False, 'message': '出勤記録に失敗しました。'}), 500


@app.route('/submit', methods=['POST'])
def submit():
    kintone_domain = os.environ.get('KINTONE_DOMAIN')
    kintone_app_id = os.environ.get('KINTONE_APP_ID')
    kintone_api_token = os.environ.get('KINTONE_API_TOKEN')
    if not all([kintone_domain, kintone_app_id, kintone_api_token]):
        return jsonify({
            'success': False,
            'message': 'サーバーにKintone設定がありません。'
        }), 500

    file_keys = {}
    error_message = None
    file_fields = [
        'photo_yield', 'photo_cluster_count', 'photo_bloom_count',
        'photo_fruit_count', 'photo_harvested_count', 'photo_npk_test_type',
        'photo_qa_text', 'photo_file'
    ]
    for field_name in file_fields:
        file_storage = request.files.get(field_name)
        file_key, error = upload_file_to_kintone(file_storage, kintone_domain,
                                                 kintone_api_token)
        if error:
            error_message = error
            break
        if file_key: file_keys[field_name] = file_key
    if error_message:
        return jsonify({'success': False, 'message': error_message}), 500

    form_data = request.form
    record_payload_data = {
        'placeID': {
            'value': form_data.get('placeID')
        },
        'houseID': {
            'value': form_data.get('houseID')
        },
        'treiID': {
            'value': form_data.get('treiID')
        },
        'memo': {
            'value': form_data.get('memo')
        },
        'username': {
            'value': form_data.get('username')
        },
        'worker_id': {
            'value': form_data.get('worker_id')
        },
        'fruit_name': {
            'value': form_data.get('fruit_name')
        },
        'yield_weight': {
            'value': form_data.get('yield_weight')
        },
        'fruit_shape': {
            'value': form_data.get('fruit_shape')
        },
        'cluster_count': {
            'value': form_data.get('cluster_count')
        },
        'bloom_count': {
            'value': form_data.get('bloom_count')
        },
        'fruit_count': {
            'value': form_data.get('fruit_count')
        },
        'harvested_count': {
            'value': form_data.get('harvested_count')
        },
        'qa_text': {
            'value': form_data.get('qa_text')
        },
        'water_ph': {
            'value': form_data.get('water_ph')
        },
        'npk_test_type': {
            'value': form_data.get('npk_test_type')
        }
    }

    if file_keys.get('photo_file'):
        record_payload_data['photo'] = {
            'value': [{
                'fileKey': file_keys['photo_file']
            }]
        }
    for field, key in file_keys.items():
        if field != 'photo_file':
            record_payload_data[field] = {'value': [{'fileKey': key}]}

    record_to_send = {
        k: v
        for k, v in record_payload_data.items() if v.get('value')
    }
    record_url = f"https://{kintone_domain}/k/v1/record.json"
    record_headers = {
        'X-Cybozu-API-Token': kintone_api_token,
        'Content-Type': 'application/json'
    }
    payload = {'app': kintone_app_id, 'record': record_to_send}
    try:
        response = requests.post(record_url,
                                 json=payload,
                                 headers=record_headers)
        response.raise_for_status()
        return jsonify({'success': True, 'message': 'Kintoneへの書き込みに成功しました。'})
    except requests.exceptions.RequestException as e:
        error_message = f"Kintone APIへのリクエストに失敗しました。: {e}"
        kintone_response = e.response.text if e.response else "No response"
        print(f"Kintone Error: {kintone_response}")
        return jsonify({
            'success': False,
            'message': error_message,
            'details': kintone_response
        }), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
