#!/usr/bin/env python3
"""
RSS 監控系統 - Flask 查看界面
根據 MVP_SPEC.md 實現簡單的 HTML 查看功能
"""

from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime
import os
import config
import logging
import secrets

app = Flask(__name__)

# 生產環境安全配置
def configure_app_security():
    """配置Flask生產環境安全設置"""
    # 1. SECRET_KEY 安全處理
    secret_key = os.environ.get('SECRET_KEY')
    if not secret_key:
        if os.environ.get('FLASK_ENV') == 'production':
            raise ValueError("生產環境必須設置 SECRET_KEY 環境變數")
        else:
            # 開發環境生成隨機密鑰
            secret_key = secrets.token_hex(32)
            print("⚠️  開發環境使用隨機生成的 SECRET_KEY")
    
    app.config['SECRET_KEY'] = secret_key
    
    # 2. 強制關閉debug模式（生產環境）
    is_production = os.environ.get('FLASK_ENV') == 'production'
    if is_production:
        app.config['DEBUG'] = False
        app.config['TESTING'] = False
        print("🔒 生產模式：DEBUG 和 TESTING 已強制關閉")
    
    return is_production

# 應用安全配置
is_production = configure_app_security()

@app.after_request
def add_security_headers(response):
    """添加安全標頭"""
    # 防止XSS攻擊
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # 內容安全政策（基礎版）
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; "
        "img-src 'self' data:;"
    )
    
    # 引薦來源政策
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    
    return response

@app.errorhandler(404)
def not_found_error(error):
    """自定義404錯誤頁面"""
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    """自定義500錯誤頁面"""
    return render_template('errors/500.html'), 500

def get_db_connection():
    """獲取數據庫連接"""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute('PRAGMA foreign_keys = ON')
    conn.row_factory = sqlite3.Row  # 使結果可以像字典一樣訪問
    return conn

def format_datetime(datetime_str):
    """格式化時間顯示"""
    if not datetime_str:
        return "未知"
    try:
        if 'T' in datetime_str:  # ISO format
            dt = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
        else:
            dt = datetime.strptime(datetime_str, '%Y-%m-%d %H:%M:%S')
        return dt.strftime('%Y-%m-%d %H:%M')
    except:
        return datetime_str

@app.route('/')
def index():
    """主頁面 - 顯示統計和最新潛在項目"""
    conn = get_db_connection()
    
    # 基礎統計
    stats = {}
    stats['total_sources'] = conn.execute('SELECT COUNT(*) FROM sources').fetchone()[0]
    stats['total_articles'] = conn.execute('SELECT COUNT(*) FROM articles').fetchone()[0]
    stats['total_projects'] = conn.execute('SELECT COUNT(*) FROM potential_projects').fetchone()[0]
    
    # 置信度統計
    confidence_stats = conn.execute('''
        SELECT confidence, COUNT(*) as count
        FROM potential_projects 
        GROUP BY confidence 
        ORDER BY 
            CASE confidence 
                WHEN 'high' THEN 1 
                WHEN 'medium' THEN 2 
                WHEN 'low' THEN 3 
            END
    ''').fetchall()
    
    # 最新發現的項目 (前20個)
    recent_projects = conn.execute('''
        SELECT 
            p.id,
            p.project_name,
            p.confidence,
            p.keywords_matched,
            p.detected_at,
            a.title as article_title,
            a.url as article_url,
            s.title as source_title
        FROM potential_projects p
        JOIN articles a ON p.article_id = a.id
        JOIN sources s ON a.source_id = s.id
        ORDER BY p.detected_at DESC
        LIMIT 20
    ''').fetchall()
    
    conn.close()
    
    return render_template('index.html', 
                         stats=stats,
                         confidence_stats=confidence_stats,
                         recent_projects=recent_projects,
                         format_datetime=format_datetime)

@app.route('/projects')
def projects():
    """項目列表頁 - 可過濾和分頁"""
    # 獲取查詢參數 - 添加輸入驗證
    confidence = request.args.get('confidence', 'all')
    if confidence not in ['all', 'high', 'medium', 'low']:
        confidence = 'all'
    
    try:
        page = max(1, int(request.args.get('page', 1)))
    except (ValueError, TypeError):
        page = 1
    per_page = 50
    
    conn = get_db_connection()
    
    # 構建查詢
    where_clause = ""
    params = []
    
    if confidence != 'all':
        where_clause = "WHERE p.confidence = ?"
        params.append(confidence)
    
    # 查詢項目
    query = f'''
        SELECT 
            p.id,
            p.project_name,
            p.confidence,
            p.keywords_matched,
            p.detected_at,
            a.title as article_title,
            a.url as article_url,
            a.published as article_published,
            s.title as source_title
        FROM potential_projects p
        JOIN articles a ON p.article_id = a.id
        JOIN sources s ON a.source_id = s.id
        {where_clause}
        ORDER BY p.detected_at DESC
        LIMIT ? OFFSET ?
    '''
    
    params.extend([per_page, (page - 1) * per_page])
    projects = conn.execute(query, params).fetchall()
    
    # 計算總數和頁數
    count_query = f'SELECT COUNT(*) FROM potential_projects p {where_clause}'
    total = conn.execute(count_query, params[:-2] if where_clause else []).fetchone()[0]
    total_pages = (total + per_page - 1) // per_page
    
    conn.close()
    
    return render_template('projects.html',
                         projects=projects,
                         current_page=page,
                         total_pages=total_pages,
                         confidence=confidence,
                         total=total,
                         format_datetime=format_datetime)

@app.route('/sources')
def sources():
    """RSS 源管理頁"""
    conn = get_db_connection()
    
    # 獲取源列表和統計
    sources_data = conn.execute('''
        SELECT 
            s.id,
            s.title,
            s.url,
            s.last_checked,
            COUNT(a.id) as article_count,
            COUNT(p.id) as project_count
        FROM sources s
        LEFT JOIN articles a ON s.id = a.source_id
        LEFT JOIN potential_projects p ON a.id = p.article_id
        GROUP BY s.id, s.title, s.url, s.last_checked
        ORDER BY project_count DESC, article_count DESC
        LIMIT 100
    ''').fetchall()
    
    conn.close()
    
    return render_template('sources.html',
                         sources=sources_data,
                         format_datetime=format_datetime)

@app.route('/api/stats')
def api_stats():
    """API 接口 - 返回統計數據"""
    conn = get_db_connection()
    
    stats = {
        'sources': conn.execute('SELECT COUNT(*) FROM sources').fetchone()[0],
        'articles': conn.execute('SELECT COUNT(*) FROM articles').fetchone()[0],
        'projects': conn.execute('SELECT COUNT(*) FROM potential_projects').fetchone()[0],
        'confidence': {}
    }
    
    confidence_data = conn.execute('''
        SELECT confidence, COUNT(*) as count
        FROM potential_projects 
        GROUP BY confidence
    ''').fetchall()
    
    for row in confidence_data:
        stats['confidence'][row['confidence']] = row['count']
    
    conn.close()
    return jsonify(stats)

@app.route('/project/<int:project_id>')
def project_detail(project_id):
    """項目詳情頁"""
    conn = get_db_connection()
    
    project = conn.execute('''
        SELECT 
            p.*,
            a.title as article_title,
            a.url as article_url,
            a.content as article_content,
            a.published as article_published,
            s.title as source_title,
            s.url as source_url
        FROM potential_projects p
        JOIN articles a ON p.article_id = a.id
        JOIN sources s ON a.source_id = s.id
        WHERE p.id = ?
    ''', (project_id,)).fetchone()
    
    conn.close()
    
    if not project:
        return "項目不存在", 404
    
    return render_template('project_detail.html',
                         project=project,
                         format_datetime=format_datetime)

if __name__ == '__main__':
    print("🌐 啟動 RSS 監控查看界面...")
    print("🔗 訪問: http://localhost:5001")
    
    # 配置日誌等級
    if is_production:
        logging.getLogger().setLevel(logging.WARNING)
        print("📊 生產模式：日誌等級設為 WARNING")
    else:
        logging.getLogger().setLevel(logging.INFO)
        print("🔧 開發模式：日誌等級設為 INFO")
    
    # 強制安全配置：生產環境絕不啟用debug
    debug_mode = False if is_production else True
    
    if is_production:
        print("🔒 生產環境安全模式啟動")
    else:
        print("🛠️  開發環境模式啟動 (debug=True)")
    
    app.run(host='0.0.0.0', port=5001, debug=debug_mode)