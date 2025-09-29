const axios = require('axios');
const fs = require('fs');
const path = require('path');
const FormData = require('form-data');
const mime = require('mime-types');

class ThreadsClient {
    constructor(config) {
        this.accessToken = config.accessToken.token;
        this.baseUrl = config.settings.threads_api.base_url;
        this.endpoints = config.settings.threads_api.endpoints;
        this.timeout = config.settings.threads_api.timeout * 1000; // 轉換為毫秒
        this.retryAttempts = config.retryAttempts;
        this.retryDelay = config.retryDelay * 1000; // 轉換為毫秒
        this.sessionApiCalls = 0;
        this.config = config;
    }

    async postSingleThread(content, imagePath = null, replyToId = null, options = {}) {
        const { rootThreadId = null, label = 'Thread' } = options;
        try {
            // Step 1: 建立貼文容器 (createContainer)
            const containerResult = await this.createContainer(content, imagePath, replyToId);
            if (!containerResult.success) {
                return containerResult;
            }

            let threadId = null;
            let containerId = null;
            const isAutoPublished = containerResult.isAutoPublished;

            // 如果使用 auto_publish_text，直接返回結果，跳過發布步驟
            if (isAutoPublished) {
                threadId = containerResult.threadId;
                this.sessionApiCalls += 1;
            } else {
                // Step 2: 發布貼文 (publishContainer) - 僅適用於圖片貼文
                const publishResult = await this.publishContainer(containerResult.containerId);
                if (!publishResult.success) {
                    return publishResult;
                }

                threadId = publishResult.threadId;
                containerId = containerResult.containerId;
                this.sessionApiCalls += 2;
            }

            const readiness = await this.waitForThreadReady(threadId, {
                containerId,
                rootThreadId,
                isAutoPublished,
                replyToId,
                label
            });

            if (!readiness.success) {
                return {
                    success: false,
                    error: readiness.error || 'Thread readiness check failed',
                    containerId,
                    threadId,
                    transient: readiness.transient !== false
                };
            }

            return {
                success: true,
                threadId,
                containerId,
                isAutoPublished,
                message: 'Thread posted successfully'
            };

        } catch (error) {
            return {
                success: false,
                error: error.message,
                containerId: null,
                threadId: null
            };
        }
    }

    async waitForThreadReady(threadId, options = {}) {
        const {
            containerId = null,
            rootThreadId = null,
            isAutoPublished = false,
            replyToId = null,
            label = 'Thread',
            maxAttempts = 12,
            delaySeconds = 5
        } = options;

        if (!threadId) {
            return {
                success: false,
                error: 'Missing threadId for readiness check',
                transient: false
            };
        }

        if (containerId) {
            const containerResult = await this.pollContainerStatus(containerId, maxAttempts, delaySeconds, label);
            if (!containerResult.success) {
                return containerResult;
            }
        }

        const resolvedRootId = rootThreadId || (replyToId ? replyToId : threadId);

        // 對 root 貼文或無法取得 root 時，不需要檢查 conversation
        if (!resolvedRootId || resolvedRootId === threadId) {
            return { success: true };
        }

        const conversationResult = await this.pollConversation(resolvedRootId, threadId, maxAttempts, delaySeconds, label);
        if (!conversationResult.success) {
            return conversationResult;
        }

        return { success: true };
    }

    async pollContainerStatus(containerId, maxAttempts, delaySeconds, label) {
        let lastError = null;

        for (let attempt = 1; attempt <= maxAttempts; attempt++) {
            try {
                const url = this.buildGraphAPIURL(containerId, {
                    fields: 'status,error_message'
                });
                const response = await this.makeRequest('GET', url);

                const status = (response.data?.status || '').toString().toUpperCase();
                const errorMessage = response.data?.error_message;

                if (['FINISHED', 'READY', 'PUBLISHED', 'SUCCESS'].includes(status)) {
                    return { success: true };
                }

                if (['ERROR', 'FAILED', 'CANCELED', 'CANCELLED'].includes(status)) {
                    return {
                        success: false,
                        error: `${label} container failed: ${errorMessage || status}`,
                        transient: false
                    };
                }

                lastError = `${label} container in ${status || 'UNKNOWN'} state`;

            } catch (error) {
                lastError = error.message;
            }

            await this.sleep(delaySeconds * 1000);
        }

        return {
            success: false,
            error: lastError || `${label} container not ready after waiting`,
            transient: true
        };
    }

    async pollConversation(rootThreadId, targetThreadId, maxAttempts, delaySeconds, label) {
        let lastError = null;

        for (let attempt = 1; attempt <= maxAttempts; attempt++) {
            try {
                const url = this.buildGraphAPIURL(`${rootThreadId}/conversation`, {
                    fields: 'id',
                    limit: 100
                });

                const response = await this.makeRequest('GET', url);
                const replies = Array.isArray(response.data?.data) ? response.data.data : [];

                if (replies.some(reply => reply.id === targetThreadId)) {
                    return { success: true };
                }

                lastError = `${label} not yet visible under conversation`;

            } catch (error) {
                lastError = error.message;
            }

            await this.sleep(delaySeconds * 1000);
        }

        return {
            success: false,
            error: lastError || `${label} reply not visible after waiting`,
            transient: true
        };
    }

    async createContainer(content, imagePath = null, replyToId = null) {
        try {
            const params = {
                media_type: imagePath ? 'IMAGE' : 'TEXT',
                text: content,
                access_token: this.accessToken
            };

            // 對純文字發文使用 auto_publish_text，一步完成創建和發布
            const shouldAutoPublish = !imagePath && !replyToId;
            if (shouldAutoPublish) {
                params.auto_publish_text = true;
            }

            if (replyToId) {
                params.reply_to_id = replyToId;
            }

            if (imagePath) {
                // 檢查圖片處理結果
                const mediaResult = await this.uploadMedia(imagePath);
                if (!mediaResult.success) {
                    if (mediaResult.fallbackToText) {
                        // 降級為純文字發文
                        params.media_type = 'TEXT';
                        delete params.image_url;
                    } else {
                        return {
                            success: false,
                            error: mediaResult.error,
                            containerId: null
                        };
                    }
                } else {
                    params.image_url = mediaResult.imageUrl;
                }
            }

            const url = this.buildGraphAPIURL(this.endpoints.create_container, params);
            const response = await this.makeRequest('POST', url, {});

            if (response.data && response.data.id) {
                // 當使用 auto_publish_text 時，返回的是已發布的 Thread ID
                const isAutoPublished = Boolean(params.auto_publish_text) && params.media_type === 'TEXT';

                return {
                    success: true,
                    containerId: isAutoPublished ? null : response.data.id,
                    threadId: isAutoPublished ? response.data.id : null,
                    isAutoPublished: isAutoPublished,
                    message: isAutoPublished ? 'Thread published directly' : 'Container created successfully'
                };
            } else {
                throw new Error('Invalid response from createContainer API');
            }

        } catch (error) {
            return {
                success: false,
                error: error.message,
                containerId: null
            };
        }
    }

    async publishContainer(containerId) {
        try {
            const params = {
                creation_id: containerId,
                access_token: this.accessToken
            };

            const url = this.buildGraphAPIURL(this.endpoints.publish_container, params);
            const response = await this.makeRequest('POST', url, {});

            if (response.data && response.data.id) {
                return {
                    success: true,
                    threadId: response.data.id,
                    message: 'Container published successfully'
                };
            } else {
                throw new Error('Invalid response from publishContainer API');
            }

        } catch (error) {
            return {
                success: false,
                error: error.message,
                threadId: null
            };
        }
    }

    async uploadMedia(imagePath) {
        try {
            // 檢查本地檔案是否存在
            const fullPath = path.resolve(this.config.getAbsolutePath(this.config.settings.paths.images), imagePath);

            if (!fs.existsSync(fullPath)) {
                return {
                    success: false,
                    error: `Image file not found: ${imagePath}`,
                    fallbackToText: true
                };
            }

            // 驗證檔案格式
            const mimeType = mime.lookup(fullPath);
            const supportedFormats = this.config.settings.limits.supported_image_formats;
            const fileExt = path.extname(fullPath).toLowerCase().slice(1);

            if (!supportedFormats.includes(fileExt)) {
                return {
                    success: false,
                    error: `Unsupported image format: ${fileExt}. Supported: ${supportedFormats.join(', ')}`,
                    fallbackToText: true
                };
            }

            // 檢查檔案大小
            const stats = fs.statSync(fullPath);
            const maxSize = this.config.settings.limits.max_image_size;

            if (stats.size > maxSize) {
                return {
                    success: false,
                    error: `Image file too large: ${stats.size} bytes (max: ${maxSize} bytes)`,
                    fallbackToText: true
                };
            }

            // MVP 階段：返回失敗狀態和原因說明
            // Threads API 需要公開 URL，本地圖片上傳功能待開發
            return {
                success: false,
                error: 'Threads API 需要公開 URL，本地圖片上傳功能待開發',
                fallbackToText: true,
                imageUrl: null
            };

            // 未來版本可在此處添加：
            // - AWS S3 上傳服務
            // - Cloudinary 圖片處理
            // - 其他第三方儲存服務

        } catch (error) {
            return {
                success: false,
                error: `Image processing error: ${error.message}`,
                fallbackToText: true
            };
        }
    }

    async validateToken() {
        try {
            const url = this.buildGraphAPIURL('me', { access_token: this.accessToken });
            const response = await this.makeRequest('GET', url);

            this.sessionApiCalls += 1;

            if (response.data && response.data.id) {
                const tokenStatus = this.config.getTokenStatus();
                return {
                    success: true,
                    isValid: tokenStatus.isValid,
                    remainingDays: tokenStatus.remainingDays,
                    expiresAt: tokenStatus.expiresAt,
                    shouldWarn: tokenStatus.shouldWarn,
                    message: tokenStatus.isValid ? 'Token is valid' : 'Token is expired'
                };
            } else {
                return {
                    success: false,
                    isValid: false,
                    error: 'Token validation failed: Invalid response'
                };
            }

        } catch (error) {
            return {
                success: false,
                isValid: false,
                error: `Token validation error: ${error.message}`
            };
        }
    }

    buildGraphAPIURL(endpoint, queryParams = {}) {
        const url = new URL(`${this.baseUrl}/${endpoint}`);

        Object.keys(queryParams).forEach(key => {
            url.searchParams.append(key, queryParams[key]);
        });

        return url.toString();
    }

    async makeRequest(method, url, data = null, attempt = 1) {
        try {
            const config = {
                method: method,
                url: url,
                timeout: this.timeout,
                headers: {
                    'User-Agent': 'Phase21-Threads-Scheduler/1.0.0'
                }
            };

            if (data && method !== 'GET') {
                if (data instanceof FormData) {
                    config.data = data;
                    config.headers = { ...config.headers, ...data.getHeaders() };
                } else {
                    config.data = data;
                    config.headers['Content-Type'] = 'application/json';
                }
            }

            const response = await axios(config);
            return response;

        } catch (error) {
            // 錯誤處理和重試機制
            if (attempt < this.retryAttempts && this.shouldRetry(error)) {
                await this.sleep(this.retryDelay * Math.pow(2, attempt - 1)); // 指數退避
                return this.makeRequest(method, url, data, attempt + 1);
            }

            // 處理不同類型的 API 錯誤
            if (error.response) {
                const status = error.response.status;
                const responseData = error.response.data;

                let errorMessage = `HTTP ${status}`;
                if (responseData && responseData.error) {
                    const { message, code, error_subcode, type } = responseData.error;
                    const details = [
                        message,
                        code ? `code=${code}` : null,
                        error_subcode ? `subcode=${error_subcode}` : null,
                        type ? `type=${type}` : null
                    ].filter(Boolean).join(' ');

                    if (details.length > 0) {
                        errorMessage += `: ${details}`;
                    }
                }

                throw new Error(errorMessage);
            } else if (error.request) {
                throw new Error('Network error: No response received');
            } else {
                throw new Error(`Request error: ${error.message}`);
            }
        }
    }

    shouldRetry(error) {
        if (!error.response) return true; // 網路錯誤，重試

        const status = error.response.status;
        // 429 (Rate Limit), 502, 503, 504 - 重試
        return [429, 502, 503, 504].includes(status);
    }

    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    getSessionUsage() {
        return {
            totalCalls: this.sessionApiCalls,
            message: `Session API usage: ${this.sessionApiCalls} calls`
        };
    }
}

module.exports = ThreadsClient;
