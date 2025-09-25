/**
 * 簡單的 Threads 發文程序 - Hello World 版本
 * 基於官方範例代碼實作
 */

const axios = require('axios');
const fs = require('fs');

// Threads API 基本設定
const THREADS_API_BASE_URL = 'https://graph.threads.net/v1.0';

// 讀取 Token
function loadToken() {
    try {
        const tokenData = JSON.parse(fs.readFileSync('token.json', 'utf8'));
        return tokenData.access_token;
    } catch (error) {
        console.error('❌ 無法讀取 token.json，請先執行 npm run auth');
        process.exit(1);
    }
}

// 建立 Graph API URL (基於官方範例的 buildGraphAPIURL 函數)
function buildGraphAPIURL(endpoint, params = {}, accessToken) {
    const url = new URL(`${THREADS_API_BASE_URL}/${endpoint}`);

    // 添加參數
    Object.keys(params).forEach(key => {
        if (params[key] !== undefined && params[key] !== null) {
            url.searchParams.append(key, params[key]);
        }
    });

    // 添加 access token
    url.searchParams.append('access_token', accessToken);

    return url.toString();
}

// 主要發文函數 - 採用 Threads API 的兩步驟流程
async function postHelloWorld() {
    const accessToken = loadToken();

    console.log('🚀 開始發文流程...');

    try {
        // 第一步：建立貼文容器 (基於官方的 /upload 路由實作)
        console.log('📝 第一步：建立貼文容器...');

        const createParams = {
            media_type: 'TEXT',
            text: 'Hello World! 🌍\n\n這是從 Phase 20 自動化工具發出的測試貼文。'
        };

        const createUrl = buildGraphAPIURL('me/threads', createParams, accessToken);

        const createResponse = await axios.post(createUrl, {}, {
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const containerId = createResponse.data.id;
        console.log(`✅ 容器建立成功，ID: ${containerId}`);

        // 第二步：發布貼文 (基於官方的 /publish 路由實作)
        console.log('🎯 第二步：發布貼文...');

        const publishParams = {
            creation_id: containerId
        };

        const publishUrl = buildGraphAPIURL('me/threads_publish', publishParams, accessToken);

        const publishResponse = await axios.post(publishUrl, {}, {
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const threadId = publishResponse.data.id;
        console.log(`🎉 貼文發布成功！`);
        console.log(`📍 Thread ID: ${threadId}`);
        console.log(`🔗 請到 Threads 應用查看你的貼文`);

        return {
            containerId,
            threadId,
            success: true
        };

    } catch (error) {
        console.error('❌ 發文失敗：');

        if (error.response?.data) {
            console.error('API 錯誤詳情：', JSON.stringify(error.response.data, null, 2));
        } else {
            console.error('錯誤訊息：', error.message);
        }

        return {
            success: false,
            error: error.message
        };
    }
}

// 執行發文
if (require.main === module) {
    postHelloWorld()
        .then(result => {
            if (result.success) {
                console.log('\n✅ 程序執行完成');
                process.exit(0);
            } else {
                console.log('\n❌ 程序執行失敗');
                process.exit(1);
            }
        })
        .catch(error => {
            console.error('❌ 未預期的錯誤：', error);
            process.exit(1);
        });
}

module.exports = { postHelloWorld, buildGraphAPIURL };