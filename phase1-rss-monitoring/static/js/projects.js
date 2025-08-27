/**
 * Projects page JavaScript functionality
 */

function updateExportLink() {
    const confidenceSelect = document.getElementById('confidence');
    const dateFilterSelect = document.getElementById('date_filter');
    const exportLink = document.getElementById('export-link');
    
    if (!confidenceSelect || !dateFilterSelect || !exportLink) {
        console.log('找不到必要的元素');
        return;
    }
    
    // 直接讀取當前選中的值
    const confidence = confidenceSelect.value || 'all';
    const dateFilter = dateFilterSelect.value || 'all';
    
    console.log('更新匯出連結:', { confidence, dateFilter });
    
    const params = new URLSearchParams();
    if (confidence !== 'all') {
        params.append('confidence', confidence);
    }
    if (dateFilter !== 'all') {
        params.append('date_filter', dateFilter);
    }
    
    const newHref = '/export/daily?' + params.toString();
    exportLink.href = newHref;
    
    console.log('新的匯出連結:', newHref);
}

// 鍵盤導航功能
document.addEventListener('DOMContentLoaded', function() {
    console.log('頁面載入完成，初始化匯出連結');
    
    // 頁面載入時立即更新匯出連結
    updateExportLink();
    
    // 綁定篩選變更事件（避免 inline JS 以符合 CSP）
    const confidenceSelect = document.getElementById('confidence');
    const dateFilterSelect = document.getElementById('date_filter');
    if (confidenceSelect) {
        confidenceSelect.addEventListener('change', () => {
            const confidence = confidenceSelect.value || 'all';
            const dateFilter = dateFilterSelect ? (dateFilterSelect.value || 'all') : 'all';
            // 變更頁面查詢參數以重新載入列表
            const params = new URLSearchParams();
            params.set('page', '1');
            params.set('confidence', confidence);
            params.set('date_filter', dateFilter);
            window.location.search = params.toString();
        });
    }
    if (dateFilterSelect) {
        dateFilterSelect.addEventListener('change', () => {
            const dateFilter = dateFilterSelect.value || 'all';
            const confidence = confidenceSelect ? (confidenceSelect.value || 'all') : 'all';
            const params = new URLSearchParams();
            params.set('page', '1');
            params.set('confidence', confidence);
            params.set('date_filter', dateFilter);
            window.location.search = params.toString();
        });
    }
    document.addEventListener('keydown', function(e) {
        // 獲取分頁信息
        const currentPageMeta = document.querySelector('meta[name="current-page"]');
        const totalPagesMeta = document.querySelector('meta[name="total-pages"]');
        const confidenceSelect = document.getElementById('confidence');
        const dateFilterSelect = document.getElementById('date_filter');
        
        if (!currentPageMeta || !totalPagesMeta) return;
        
        const currentPage = parseInt(currentPageMeta.content);
        const totalPages = parseInt(totalPagesMeta.content);
        const confidence = confidenceSelect ? confidenceSelect.value : 'all';
        const dateFilter = dateFilterSelect ? dateFilterSelect.value : 'all';
        
        if (e.key === 'ArrowLeft' && currentPage > 1) {
            window.location.href = `?page=${currentPage - 1}&confidence=${encodeURIComponent(confidence)}&date_filter=${encodeURIComponent(dateFilter)}`;
        } else if (e.key === 'ArrowRight' && currentPage < totalPages) {
            window.location.href = `?page=${currentPage + 1}&confidence=${encodeURIComponent(confidence)}&date_filter=${encodeURIComponent(dateFilter)}`;
        }
    });
});
