/**
 * Phase 20 - Threads API Token 獲取系統
 * 專用的 OAuth 認證工具，獲取並儲存 Threads API Access Token
 */

const express = require('express');
const axios = require('axios');
const open = require('open');
const fs = require('fs');
const path = require('path');
const https = require('https');
const { URLSearchParams } = require('url');

// 載入環境變數
require('dotenv').config();

const app = express();

// 從環境變數讀取配置
const {
    THREADS_APP_ID,
    THREADS_API_SECRET,
    CALLBACK_PORT = 8000,
    CALLBACK_HOST = 'localhost',
    OAUTH_SCOPES = 'threads_basic,threads_content_publish'
} = process.env;

// Threads API 基本 URL
const THREADS_AUTH_BASE_URL = 'https://www.threads.net';
const THREADS_API_BASE_URL = 'https://graph.threads.net';

// 檢查必要的環境變數
function validateEnvironment() {
    const required = ['THREADS_APP_ID', 'THREADS_API_SECRET'];
    const missing = required.filter(key => !process.env[key]);

    if (missing.length > 0) {
        console.error('❌ 缺少必要的環境變數:');
        missing.forEach(key => console.error(`   - ${key}`));
        console.error('\n請複製 .env.template 為 .env 並填入正確的值');
        process.exit(1);
    }
}

// 建立 OAuth 授權 URL
function buildAuthURL() {
    const redirectURI = `https://${CALLBACK_HOST}:${CALLBACK_PORT}/callback`;
    const params = new URLSearchParams({
        client_id: THREADS_APP_ID,
        redirect_uri: redirectURI,
        scope: OAUTH_SCOPES,
        response_type: 'code'
    });

    return `${THREADS_AUTH_BASE_URL}/oauth/authorize?${params.toString()}`;
}

// 交換授權碼獲取 Access Token 並延期至 60 天
async function exchangeCodeForToken(code) {
    const redirectURI = `https://${CALLBACK_HOST}:${CALLBACK_PORT}/callback`;
    const tokenURL = `${THREADS_API_BASE_URL}/oauth/access_token`;

    try {
        console.log('🔄 正在交換授權碼獲取短期 Token...');

        // 步驟 1: 獲取短期 Token (1小時)
        const response = await axios.post(
            tokenURL,
            new URLSearchParams({
                client_id: THREADS_APP_ID,
                client_secret: THREADS_API_SECRET,
                grant_type: 'authorization_code',
                redirect_uri: redirectURI,
                code: code
            }),
            {
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded'
                }
            }
        );

        const shortLivedToken = response.data.access_token;
        console.log('✅ 短期 Token 獲取成功');

        // 步驟 2: 將短期 Token 交換為長期 Token (60天)
        console.log('🔄 正在將短期 Token 交換為長期 Token (60天)...');

        const extendTokenURL = `${THREADS_API_BASE_URL}/access_token?grant_type=th_exchange_token&client_secret=${THREADS_API_SECRET}&access_token=${shortLivedToken}`;

        const extendResponse = await axios.get(extendTokenURL);

        console.log('✅ 長期 Token 交換成功');
        console.log('🔍 DEBUG: 短期 Token 回應:', JSON.stringify(response.data, null, 2));
        console.log('🔍 DEBUG: 長期 Token 回應:', JSON.stringify(extendResponse.data, null, 2));

        return {
            ...response.data,
            access_token: extendResponse.data.access_token,
            expires_in: extendResponse.data.expires_in,
            token_type: extendResponse.data.token_type || 'extended',
            // 保留原始 API 回應以供檢查
            original_short_token_response: response.data,
            original_long_token_response: extendResponse.data
        };

    } catch (error) {
        console.error('❌ Token 交換失敗:', error.response?.data || error.message);
        throw error;
    }
}

// 儲存 Token 到 JSON 檔案
function saveToken(tokenData) {
    const tokenInfo = {
        access_token: tokenData.access_token,
        token_type: tokenData.token_type || 'bearer',
        expires_in: tokenData.expires_in,
        created_at: new Date().toISOString(),
        scopes: OAUTH_SCOPES.split(',')
    };

    const tokenPath = path.join(__dirname, 'token.json');

    try {
        fs.writeFileSync(tokenPath, JSON.stringify(tokenInfo, null, 2));
        console.log('✅ Token 已成功儲存到:', tokenPath);
        return tokenPath;
    } catch (error) {
        console.error('❌ Token 儲存失敗:', error.message);
        throw error;
    }
}

// Express 路由設定
app.use(express.json());

// 首頁路由 - 開始認證流程
app.get('/', (req, res) => {
    const authURL = buildAuthURL();
    console.log('🔄 重定向到 Threads 認證頁面...');
    res.redirect(authURL);
});

// OAuth 回調路由
app.get('/callback', async (req, res) => {
    const { code, error } = req.query;

    // 處理用戶拒絕授權的情況
    if (error) {
        console.error('❌ 用戶拒絕授權或發生錯誤:', error);
        res.send(`
            <h2>❌ 認證失敗</h2>
            <p>錯誤: ${error}</p>
            <p>請重新啟動程式並重試。</p>
        `);
        setTimeout(() => process.exit(1), 2000);
        return;
    }

    // 檢查是否收到授權碼
    if (!code) {
        console.error('❌ 未收到授權碼');
        res.send(`
            <h2>❌ 認證失敗</h2>
            <p>未收到有效的授權碼</p>
            <p>請重新啟動程式並重試。</p>
        `);
        setTimeout(() => process.exit(1), 2000);
        return;
    }

    try {
        // 交換授權碼獲取 Token
        const tokenData = await exchangeCodeForToken(code);

        // 儲存 Token
        const tokenPath = saveToken(tokenData);

        // 顯示成功頁面
        res.send(`
            <h2>🎉 認證成功！</h2>
            <p>✅ Token 已成功獲取並儲存</p>
            <p>📄 檔案位置: ${tokenPath}</p>
            <p>🔧 現在可以執行 <code>npm run test</code> 來驗證 Token 有效性</p>
            <hr>
            <p><strong>下一步：</strong></p>
            <ol>
                <li>關閉這個瀏覽器頁面</li>
                <li>在終端機執行 <code>npm run test</code> 驗證 Token</li>
                <li>開始使用 Threads API！</li>
            </ol>
        `);

        // 自動關閉伺服器
        console.log('🎉 認證流程完成！');
        console.log('🔧 執行 npm run test 來驗證 Token 有效性');
        setTimeout(() => {
            console.log('⏹️ 正在關閉認證伺服器...');
            server.close(() => {
                console.log('✅ 認證完成，程式結束');
                process.exit(0);
            });
        }, 3000);

    } catch (error) {
        console.error('❌ Token 獲取過程發生錯誤:', error.message);
        res.send(`
            <h2>❌ Token 獲取失敗</h2>
            <p>錯誤訊息: ${error.message}</p>
            <p>請檢查 APP_ID 和 API_SECRET 是否正確設定。</p>
        `);
        setTimeout(() => process.exit(1), 2000);
    }
});

// 生成自簽名 SSL 證書 (僅供開發使用)
function generateSelfSignedCert() {
    const forge = require('node-forge');
    const keys = forge.pki.rsa.generateKeyPair(2048);
    const cert = forge.pki.createCertificate();

    cert.publicKey = keys.publicKey;
    cert.serialNumber = '01';
    cert.validity.notBefore = new Date();
    cert.validity.notAfter = new Date();
    cert.validity.notAfter.setFullYear(cert.validity.notBefore.getFullYear() + 1);

    const attrs = [{
        name: 'commonName',
        value: 'localhost'
    }];

    cert.setSubject(attrs);
    cert.setIssuer(attrs);
    cert.sign(keys.privateKey);

    return {
        key: forge.pki.privateKeyToPem(keys.privateKey),
        cert: forge.pki.certificateToPem(cert)
    };
}

// 啟動認證流程
async function startAuthFlow() {
    console.log('🚀 Phase 20 - Threads API Token 獲取系統');
    console.log('=' .repeat(50));

    // 驗證環境設定
    validateEnvironment();

    // 檢查是否已有 Token
    const tokenPath = path.join(__dirname, 'token.json');
    if (fs.existsSync(tokenPath)) {
        console.log('⚠️  發現現有的 token.json 檔案');
        console.log('如需重新認證，請先刪除 token.json 檔案');
        process.exit(0);
    }

    const port = parseInt(CALLBACK_PORT);
    const authURL = `https://${CALLBACK_HOST}:${port}`;

    console.log(`🌐 認證伺服器將在 ${authURL} 啟動`);
    console.log(`🔗 授權完成後會回調到: ${authURL}/callback`);
    console.log('⚠️  使用自簽名 SSL 證書，瀏覽器會顯示安全性警告 (正常現象)');
    console.log('');

    // 生成 SSL 證書
    console.log('🔒 正在生成 SSL 證書...');
    const sslOptions = generateSelfSignedCert();

    // 啟動 HTTPS Express 伺服器
    const server = https.createServer(sslOptions, app).listen(port, CALLBACK_HOST, async () => {
        console.log(`✅ HTTPS 認證伺服器已啟動: ${authURL}`);
        console.log('🔄 正在自動開啟瀏覽器...');
        console.log('⚠️  瀏覽器可能顯示「不安全」警告，請點擊「繼續前往」');

        try {
            // 自動開啟瀏覽器
            await open(authURL);
            console.log('🌐 瀏覽器已開啟，請在瀏覽器中完成 Threads 認證');
        } catch (error) {
            console.error('⚠️  無法自動開啟瀏覽器，請手動開啟:', authURL);
        }
    });

    // 全域錯誤處理
    server.on('error', (error) => {
        if (error.code === 'EADDRINUSE') {
            console.error(`❌ 端口 ${port} 已被佔用，請嘗試不同的 CALLBACK_PORT`);
        } else {
            console.error('❌ 伺服器啟動失敗:', error.message);
        }
        process.exit(1);
    });

    // 優雅關閉處理
    process.on('SIGINT', () => {
        console.log('\n🛑 收到關閉信號，正在關閉伺服器...');
        server.close(() => {
            console.log('✅ 伺服器已關閉');
            process.exit(0);
        });
    });

    // 將伺服器實例存到全域以便回調中使用
    global.server = server;
}

// 如果直接執行此檔案，啟動認證流程
if (require.main === module) {
    startAuthFlow().catch(error => {
        console.error('❌ 認證流程啟動失敗:', error.message);
        process.exit(1);
    });
}

module.exports = { startAuthFlow };