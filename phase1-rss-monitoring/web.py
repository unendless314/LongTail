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
from db import get_direct_connection as get_db_connection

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
    
    date_filter = request.args.get('date_filter', 'all')
    if date_filter not in ['all', 'today', 'yesterday', 'week']:
        date_filter = 'all'
    
    try:
        page = max(1, int(request.args.get('page', 1)))
    except (ValueError, TypeError):
        page = 1
    per_page = 50
    
    conn = get_db_connection()
    
    # 構建查詢
    where_conditions = []
    params = []
    
    # 置信度篩選
    if confidence != 'all':
        where_conditions.append("p.confidence = ?")
        params.append(confidence)
    
    # 日期篩選
    if date_filter == 'today':
        where_conditions.append("DATE(p.detected_at) = DATE('now')")
    elif date_filter == 'yesterday':
        where_conditions.append("DATE(p.detected_at) = DATE('now', '-1 day')")
    elif date_filter == 'week':
        where_conditions.append("DATE(p.detected_at) >= DATE('now', '-7 days')")
    # 'all' 不添加日期條件
    
    # 組合 WHERE 子句
    where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
    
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
    
    # 計算總數和頁數 - 使用相同的篩選條件
    if where_clause:
        count_query = f'''
            SELECT COUNT(*) 
            FROM potential_projects p
            JOIN articles a ON p.article_id = a.id
            JOIN sources s ON a.source_id = s.id
            {where_clause}
        '''
        total = conn.execute(count_query, params[:-2]).fetchone()[0]
    else:
        count_query = 'SELECT COUNT(*) FROM potential_projects p'
        total = conn.execute(count_query).fetchone()[0]
    total_pages = (total + per_page - 1) // per_page
    
    conn.close()
    
    return render_template('projects.html',
                         projects=projects,
                         current_page=page,
                         total_pages=total_pages,
                         confidence=confidence,
                         date_filter=date_filter,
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

@app.route('/articles')
def articles():
    """文章列表頁 - 按發布日期降序排列"""
    # 獲取查詢參數
    sort_by = request.args.get('sort', 'published')  # published, found_at, title
    order = request.args.get('order', 'desc')  # desc, asc
    source_id = request.args.get('source', '')
    date_filter = request.args.get('date', '')  # today, week, month
    
    try:
        page = max(1, int(request.args.get('page', 1)))
    except (ValueError, TypeError):
        page = 1
    per_page = 50
    
    # 參數驗證
    if sort_by not in ['published', 'found_at', 'title']:
        sort_by = 'published'
    if order not in ['desc', 'asc']:
        order = 'desc'
    
    conn = get_db_connection()
    
    # 構建查詢條件
    where_conditions = []
    params = []
    
    if source_id and source_id.isdigit():
        where_conditions.append("a.source_id = ?")
        params.append(int(source_id))
    
    if date_filter:
        if date_filter == 'today':
            where_conditions.append("DATE(a.found_at) = DATE('now')")
        elif date_filter == 'week':
            where_conditions.append("a.found_at >= datetime('now', '-7 days')")
        elif date_filter == 'month':
            where_conditions.append("a.found_at >= datetime('now', '-30 days')")
    
    where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
    
    # 處理排序
    sort_column = {
        'published': 'COALESCE(a.published, a.found_at)',
        'found_at': 'a.found_at', 
        'title': 'a.title'
    }[sort_by]
    
    # 查詢文章
    query = f'''
        SELECT 
            a.id,
            a.title,
            a.url,
            a.published,
            a.found_at,
            s.title as source_title,
            s.id as source_id,
            p.project_name,
            p.confidence
        FROM articles a
        JOIN sources s ON a.source_id = s.id
        LEFT JOIN potential_projects p ON p.article_id = a.id
        {where_clause}
        ORDER BY {sort_column} {order.upper()}
        LIMIT ? OFFSET ?
    '''
    
    params.extend([per_page, (page - 1) * per_page])
    articles = conn.execute(query, params).fetchall()
    
    # 計算總數
    count_query = f'SELECT COUNT(*) FROM articles a JOIN sources s ON a.source_id = s.id {where_clause}'
    total = conn.execute(count_query, params[:-2]).fetchone()[0]
    total_pages = (total + per_page - 1) // per_page
    
    # 獲取來源列表用於篩選
    sources = conn.execute('SELECT id, title FROM sources ORDER BY title').fetchall()
    
    conn.close()
    
    return render_template('articles.html',
                         articles=articles,
                         sources=sources,
                         current_page=page,
                         total_pages=total_pages,
                         total=total,
                         sort_by=sort_by,
                         order=order,
                         source_id=source_id,
                         date_filter=date_filter,
                         format_datetime=format_datetime)

@app.route('/export/daily')
def export_daily():
    """根據篩選條件匯出項目為 CSV

    支援參數：
    - confidence: all|high|medium|low（預設 all）
    - date_filter: today|yesterday|week|month|all（可用 date 別名）
    - source: RSS 來源 ID（可選）
    """
    import csv
    import io
    from flask import make_response
    
    # 獲取查詢參數
    confidence = request.args.get('confidence', 'all')
    # 兼容 articles 頁的參數名 'date'
    date_filter = request.args.get('date_filter') or request.args.get('date') or 'today'
    raw_source = request.args.get('source')
    
    # 參數驗證
    if confidence not in ['all', 'high', 'medium', 'low']:
        confidence = 'all'
    # 空字串等同 all
    if not date_filter:
        date_filter = 'all'
    if date_filter not in ['today', 'all', 'yesterday', 'week', 'month']:
        date_filter = 'today'
    
    conn = get_db_connection()
    
    # 構建查詢條件
    where_conditions = []
    params = []
    
    # 置信度篩選
    if confidence != 'all':
        where_conditions.append("p.confidence = ?")
        params.append(confidence)
    
    # 日期篩選
    if date_filter == 'today':
        where_conditions.append("DATE(p.detected_at) = DATE('now')")
    elif date_filter == 'yesterday':
        where_conditions.append("DATE(p.detected_at) = DATE('now', '-1 day')")
    elif date_filter == 'week':
        where_conditions.append("DATE(p.detected_at) >= DATE('now', '-7 days')")
    elif date_filter == 'month':
        where_conditions.append("DATE(p.detected_at) >= DATE('now', '-30 days')")
    # 'all' 不添加日期條件
    
    # 來源篩選（可選）
    if raw_source and raw_source.isdigit():
        where_conditions.append("s.id = ?")
        params.append(int(raw_source))
    
    # 組合 WHERE 子句
    where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
    
    # 獲取潛在項目
    query = f'''
        SELECT 
            p.id,
            p.project_name,
            p.confidence,
            p.keywords_matched,
            p.detected_at,
            a.title as article_title,
            a.url as article_url,
            a.published,
            a.found_at,
            s.title as source_title
        FROM potential_projects p
        JOIN articles a ON p.article_id = a.id
        JOIN sources s ON a.source_id = s.id
        {where_clause}
        ORDER BY p.detected_at DESC
    '''
    
    projects = conn.execute(query, params).fetchall()
    
    conn.close()
    
    # 創建 CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 寫入標題行
    writer.writerow([
        'ID', '項目名稱', '信心度', '關鍵詞', '發現時間',
        '文章標題', '文章URL', '發布時間', '來源'
    ])
    
    # 寫入數據
    for project in projects:
        writer.writerow([
            project['id'],
            project['project_name'] or 'Unknown',
            project['confidence'],
            project['keywords_matched'],
            format_datetime(project['detected_at']),
            project['article_title'],
            project['article_url'],
            format_datetime(project['published']),
            project['source_title']
        ])
    
    # 創建響應
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    
    # 智慧文件名
    if date_filter == 'all':
        filename_suffix = 'all_projects'
    elif date_filter == 'week':
        filename_suffix = 'week_projects'
    elif date_filter == 'yesterday':
        filename_suffix = 'yesterday_projects'
    else:  # today
        filename_suffix = 'daily_projects'
    
    if confidence != 'all':
        filename_suffix += f'_{confidence}'
    if raw_source and raw_source.isdigit():
        filename_suffix += f'_source{int(raw_source)}'
    
    today = datetime.now().strftime('%Y-%m-%d')
    filename = f'{filename_suffix}_{today}.csv'
    response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response

@app.route('/health')
def health_dashboard():
    """系統健康狀態面板"""
    conn = get_db_connection()
    
    # 基本源統計
    source_stats = conn.execute('''
        SELECT 
            COUNT(*) as total_sources,
            SUM(CASE WHEN disabled = 1 THEN 1 ELSE 0 END) as disabled_sources,
            SUM(CASE WHEN disabled = 0 THEN 1 ELSE 0 END) as active_sources
        FROM sources
    ''').fetchone()
    
    # 最近運行統計
    recent_runs = conn.execute('''
        SELECT 
            id,
            datetime(started_at) as started_at,
            datetime(finished_at) as finished_at,
            total_sources,
            processed_sources,
            new_articles,
            ok,
            errors,
            CASE 
                WHEN finished_at IS NULL THEN '運行中'
                ELSE printf('%.1f', (julianday(finished_at) - julianday(started_at)) * 24 * 60)
            END as duration_minutes
        FROM run_history 
        ORDER BY id DESC 
        LIMIT 10
    ''').fetchall()
    
    # 今日統計
    today_stats = conn.execute('''
        SELECT 
            COUNT(*) as articles_found,
            COUNT(DISTINCT a.source_id) as active_sources_today
        FROM articles a
        WHERE DATE(a.found_at) = DATE('now')
    ''').fetchone()
    
    # 獲取健康度統計
    if recent_runs:
        latest_run_id = recent_runs[0]['id']
        health_breakdown = conn.execute('''
            SELECT 
                outcome,
                COUNT(*) as count,
                ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM fetch_logs WHERE run_id = ?), 1) as percentage
            FROM fetch_logs 
            WHERE run_id = ?
            GROUP BY outcome
            ORDER BY count DESC
        ''', (latest_run_id, latest_run_id)).fetchall()
    else:
        health_breakdown = []
    
    # 問題源列表（最近被禁用的）
    disabled_sources = conn.execute('''
        SELECT 
            s.id,
            s.title,
            s.url,
            datetime(s.last_checked) as last_checked,
            'disabled' as status
        FROM sources s
        WHERE s.disabled = 1
        ORDER BY s.last_checked DESC
        LIMIT 20
    ''').fetchall()
    
    # 最近的錯誤源（從最新運行）
    if recent_runs:
        error_sources = conn.execute('''
            SELECT 
                s.id,
                s.title,
                s.url,
                fl.outcome,
                datetime(s.last_checked) as last_checked
            FROM fetch_logs fl
            JOIN sources s ON s.id = fl.source_id
            WHERE fl.run_id = ? AND fl.outcome IN ('error', 'error_temp', 'error_perm', 'error_auth')
            ORDER BY s.last_checked DESC
            LIMIT 10
        ''', (latest_run_id,)).fetchall()
    else:
        error_sources = []
    
    # 高效源統計（最多新文章）
    productive_sources = conn.execute('''
        SELECT 
            s.title,
            COUNT(a.id) as articles_today,
            datetime(s.last_checked) as last_checked
        FROM sources s
        LEFT JOIN articles a ON s.id = a.source_id AND DATE(a.found_at) = DATE('now')
        WHERE s.disabled = 0
        GROUP BY s.id, s.title
        HAVING articles_today > 0
        ORDER BY articles_today DESC
        LIMIT 10
    ''').fetchall()
    
    conn.close()
    
    return render_template('health_dashboard.html',
                         source_stats=source_stats,
                         recent_runs=recent_runs,
                         today_stats=today_stats,
                         health_breakdown=health_breakdown,
                         disabled_sources=disabled_sources,
                         error_sources=error_sources,
                         productive_sources=productive_sources,
                         format_datetime=format_datetime)

@app.route('/health/enable/<int:source_id>')
def enable_source(source_id):
    """重新啟用指定的RSS源"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('UPDATE sources SET disabled = 0 WHERE id = ?', (source_id,))
        conn.commit()
        
        # 獲取源標題用於反饋
        source = cursor.execute('SELECT title FROM sources WHERE id = ?', (source_id,)).fetchone()
        source_title = source['title'] if source else f'ID {source_id}'
        
        conn.close()
        return jsonify({'success': True, 'message': f'已重新啟用源: {source_title}'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': f'啟用失敗: {str(e)}'})

@app.route('/health/disable/<int:source_id>')  
def disable_source(source_id):
    """禁用指定的RSS源"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 獲取源標題
        source = cursor.execute('SELECT title FROM sources WHERE id = ?', (source_id,)).fetchone()
        source_title = source['title'] if source else f'ID {source_id}'
        
        cursor.execute('UPDATE sources SET disabled = 1 WHERE id = ?', (source_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': f'已禁用源: {source_title}'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': f'禁用失敗: {str(e)}'})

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
