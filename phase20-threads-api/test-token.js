/**
 * Phase 20 - Token 驗證程式
 * 測試儲存的 Threads API Token 是否有效
 */

const axios = require('axios');
const fs = require('fs');
const path = require('path');

// Threads API 基本 URL
const THREADS_API_BASE_URL = 'https://graph.threads.net';

// 讀取儲存的 Token
function loadToken() {
    const tokenPath = path.join(__dirname, 'token.json');

    if (!fs.existsSync(tokenPath)) {
        console.error('❌ 找不到 token.json 檔案');
        console.error('請先執行 npm run auth 來獲取 Token');
        process.exit(1);
    }

    try {
        const tokenContent = fs.readFileSync(tokenPath, 'utf8');
        const tokenData = JSON.parse(tokenContent);

        if (!tokenData.access_token) {
            console.error('❌ token.json 檔案格式錯誤，缺少 access_token');
            process.exit(1);
        }

        return tokenData;
    } catch (error) {
        console.error('❌ 無法讀取 token.json 檔案:', error.message);
        process.exit(1);
    }
}

// 建立 Threads API URL
function buildApiURL(endpoint, params = {}, accessToken) {
    const url = new URL(`${THREADS_API_BASE_URL}/${endpoint}`);

    // 加入 access_token
    url.searchParams.set('access_token', accessToken);

    // 加入其他參數
    Object.entries(params).forEach(([key, value]) => {
        url.searchParams.set(key, value);
    });

    return url.toString();
}

// 測試 Token 有效性 - 獲取用戶基本資訊
async function testUserInfo(accessToken) {
    try {
        console.log('🔄 正在測試用戶資訊端點...');

        const apiUrl = buildApiURL('me', {
            fields: 'id,username,name,threads_profile_picture_url,threads_biography'
        }, accessToken);

        const response = await axios.get(apiUrl);
        return response.data;
    } catch (error) {
        throw new Error(`用戶資訊獲取失敗: ${error.response?.data?.error?.message || error.message}`);
    }
}

// 測試 Token 有效性 - 檢查權限範圍
async function testTokenScopes(accessToken) {
    try {
        console.log('🔄 正在檢查 Token 權限範圍...');

        const apiUrl = buildApiURL('me/threads_publishing_limit', {}, accessToken);
        const response = await axios.get(apiUrl);
        return response.data;
    } catch (error) {
        // 這個端點可能會失敗，但不是致命錯誤
        return {
            warning: `權限檢查失敗: ${error.response?.data?.error?.message || error.message}`
        };
    }
}

// 檢查 Token 是否過期
function checkTokenExpiration(tokenData) {
    if (!tokenData.expires_in || !tokenData.created_at) {
        return { expired: false, message: 'Token 無過期時間資訊' };
    }

    const createdAt = new Date(tokenData.created_at);
    const expiresIn = tokenData.expires_in * 1000; // 轉換為毫秒
    const expiresAt = new Date(createdAt.getTime() + expiresIn);
    const now = new Date();

    const expired = now > expiresAt;
    const timeLeft = Math.max(0, expiresAt - now);

    return {
        expired,
        expiresAt: expiresAt.toISOString(),
        timeLeft: Math.floor(timeLeft / 1000), // 剩餘秒數
        message: expired ? 'Token 已過期' : `Token 還有 ${Math.floor(timeLeft / (1000 * 60 * 60 * 24))} 天有效`
    };
}

// 格式化顯示驗證結果
function displayResults(tokenData, userInfo, scopeInfo, expirationInfo) {
    console.log('\n' + '='.repeat(60));
    console.log('🎉 TOKEN 驗證結果');
    console.log('='.repeat(60));

    // Token 基本資訊
    console.log('\n📋 Token 基本資訊:');
    console.log(`   Token 類型: ${tokenData.token_type || 'bearer'}`);
    console.log(`   創建時間: ${new Date(tokenData.created_at).toLocaleString()}`);
    console.log(`   權限範圍: ${tokenData.scopes?.join(', ') || '未知'}`);

    // 過期狀態
    console.log('\n⏰ 過期狀態:');
    if (expirationInfo.expired) {
        console.log(`   ❌ ${expirationInfo.message}`);
        console.log(`   到期時間: ${new Date(expirationInfo.expiresAt).toLocaleString()}`);
    } else {
        console.log(`   ✅ ${expirationInfo.message}`);
        if (expirationInfo.expiresAt !== 'Invalid Date') {
            console.log(`   到期時間: ${new Date(expirationInfo.expiresAt).toLocaleString()}`);
        }
    }

    // 用戶資訊
    console.log('\n👤 用戶資訊:');
    console.log(`   用戶 ID: ${userInfo.id}`);
    console.log(`   用戶名稱: ${userInfo.username || '未設定'}`);
    console.log(`   顯示名稱: ${userInfo.name || '未設定'}`);
    if (userInfo.threads_biography) {
        console.log(`   個人簡介: ${userInfo.threads_biography}`);
    }

    // 權限測試
    console.log('\n🔐 權限測試:');
    if (scopeInfo.warning) {
        console.log(`   ⚠️  ${scopeInfo.warning}`);
    } else {
        console.log('   ✅ 發文權限檢查通過');
        if (scopeInfo.quota_usage) {
            console.log(`   📊 API 配額使用狀況可查詢`);
        }
    }

    console.log('\n' + '='.repeat(60));

    if (expirationInfo.expired) {
        console.log('❌ Token 已過期，請重新執行 npm run auth 獲取新的 Token');
        return false;
    } else {
        console.log('✅ Token 驗證成功！可以開始使用 Threads API');
        return true;
    }
}

// 主要驗證流程
async function validateToken() {
    console.log('🧪 Phase 20 - Threads API Token 驗證程式');
    console.log('=' .repeat(50));

    try {
        // 載入 Token
        console.log('📄 正在載入 Token...');
        const tokenData = loadToken();
        console.log('✅ Token 檔案載入成功');

        // 檢查過期狀態
        const expirationInfo = checkTokenExpiration(tokenData);

        // 測試用戶資訊端點
        const userInfo = await testUserInfo(tokenData.access_token);
        console.log('✅ 用戶資訊獲取成功');

        // 測試權限範圍
        const scopeInfo = await testTokenScopes(tokenData.access_token);

        // 顯示驗證結果
        const isValid = displayResults(tokenData, userInfo, scopeInfo, expirationInfo);

        // 結束程式
        process.exit(isValid ? 0 : 1);

    } catch (error) {
        console.log('\n' + '='.repeat(60));
        console.log('❌ TOKEN 驗證失敗');
        console.log('='.repeat(60));
        console.error(`\n錯誤訊息: ${error.message}`);

        console.log('\n🔧 可能的解決方案:');
        console.log('1. 檢查 token.json 檔案是否存在且格式正確');
        console.log('2. 檢查網路連線是否正常');
        console.log('3. Token 可能已過期，請重新執行 npm run auth');
        console.log('4. 檢查 Meta App 設定是否正確');

        process.exit(1);
    }
}

// 顯示使用說明
function showHelp() {
    console.log('📖 Token 驗證程式使用說明');
    console.log('=' .repeat(40));
    console.log('');
    console.log('用法:');
    console.log('  npm run test     # 驗證當前 Token');
    console.log('  node test-token.js # 直接執行驗證');
    console.log('');
    console.log('功能:');
    console.log('  ✅ 檢查 Token 是否有效');
    console.log('  ✅ 顯示用戶基本資訊');
    console.log('  ✅ 檢查 Token 過期狀態');
    console.log('  ✅ 測試 API 權限範圍');
    console.log('');
    console.log('注意事項:');
    console.log('  - 執行前請確保已透過 npm run auth 獲取 Token');
    console.log('  - 需要穩定的網路連線');
    console.log('');
}

// 處理命令行參數
if (process.argv.includes('--help') || process.argv.includes('-h')) {
    showHelp();
    process.exit(0);
}

// 如果直接執行此檔案，開始驗證流程
if (require.main === module) {
    validateToken().catch(error => {
        console.error('❌ 程式執行失敗:', error.message);
        process.exit(1);
    });
}

module.exports = { validateToken, loadToken };