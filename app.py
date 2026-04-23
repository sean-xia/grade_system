"""
成绩查询系统 - Flask后端
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for
import pandas as pd
import json
import os
from datetime import datetime

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 数据文件路径
DATA_FILE = '/home/xhx/scores.xlsx'
JSON_FILE = '/home/xhx/scores.json'


def load_scores():
    """从Excel加载成绩数据"""
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_excel(DATA_FILE)
            return df.to_dict('records')
        except Exception as e:
            print(f"加载数据失败: {e}")
            return []
    return []


def save_to_json():
    """将Excel数据转换为JSON便于前端使用"""
    df = pd.read_excel(DATA_FILE)
    data = df.to_dict('records')
    with open(JSON_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return len(data)


@app.route('/')
def index():
    """首页 - 选择学生查询或管理入口"""
    return render_template('index.html')


@app.route('/student')
def student_query():
    """学生成绩查询页面"""
    return render_template('student_query.html')


@app.route('/api/scores')
def get_scores():
    """获取所有成绩数据（JSON API）"""
    scores = load_scores()
    return jsonify(scores)


@app.route('/api/query', methods=['POST'])
def query_score():
    """根据学号查询成绩"""
    data = request.get_json()
    student_id = data.get('student_id', '').strip()
    
    if not student_id:
        return jsonify({'success': False, 'message': '请输入学号'})
    
    scores = load_scores()
    
    for record in scores:
        if str(record.get('学号')) == student_id:
            return jsonify({
                'success': True,
                'data': record
            })
    
    return jsonify({
        'success': False,
        'message': f'未找到学号为 {student_id} 的学生'
    })


@app.route('/admin')
def admin():
    """管理员页面"""
    return render_template('admin_upload.html')


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """上传Excel文件更新成绩数据"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '没有文件'})
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': '未选择文件'})
    
    if file and file.filename.endswith('.xlsx'):
        try:
            # 保存文件
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f'scores_backup_{timestamp}.xlsx'
            
            # 如果有旧文件，先备份
            if os.path.exists(DATA_FILE):
                backup_path = os.path.join(app.config['UPLOAD_FOLDER'], backup_name)
                os.rename(DATA_FILE, backup_path)
            
            # 保存新文件
            file.save(DATA_FILE)
            
            # 更新JSON
            count = save_to_json()
            
            return jsonify({
                'success': True,
                'message': f'上传成功！共 {count} 条记录'
            })
        except Exception as e:
            return jsonify({'success': False, 'message': f'上传失败: {str(e)}'})
    
    return jsonify({'success': False, 'message': '仅支持 .xlsx 格式'})


@app.route('/api/stats')
def get_stats():
    """获取统计信息"""
    scores = load_scores()
    if not scores:
        return jsonify({
            'total': 0,
            'classes': [],
            'subjects': ['语文', '数学', '英语']
        })
    
    # 班级统计
    classes = {}
    for record in scores:
        cls = record.get('班级', '未知')
        if cls not in classes:
            classes[cls] = 0
        classes[cls] += 1
    
    # 科目统计
    subjects = ['语文', '数学', '英语']
    subject_stats = {}
    for subj in subjects:
        scores_list = [r.get(subj, 0) for r in scores if r.get(subj) is not None]
        if scores_list:
            subject_stats[subj] = {
                'avg': round(sum(scores_list) / len(scores_list), 1),
                'max': max(scores_list),
                'min': min(scores_list)
            }
    
    return jsonify({
        'total': len(scores),
        'classes': classes,
        'subjects': subject_stats
    })


if __name__ == '__main__':
    # 启动时转换数据到JSON
    if os.path.exists(DATA_FILE):
        save_to_json()
        print(f"已加载 {os.path.getsize(DATA_FILE)} bytes 数据")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
