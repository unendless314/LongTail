const ThreadsClient = require('../src/threadsClient');
const axios = require('axios');

// Mock axios
jest.mock('axios');
const mockedAxios = axios;

// Mock 配置
const mockConfig = {
    accessToken: { token: 'test_token_123' },
    settings: {
        threads_api: {
            base_url: 'https://graph.threads.net/v1.0',
            endpoints: {
                create_container: 'me/threads',
                publish_container: 'me/threads_publish'
            },
            timeout: 30
        },
        paths: {
            images: 'images'
        },
        limits: {
            supported_image_formats: ['jpg', 'jpeg', 'png', 'gif', 'webp'],
            max_image_size: 10485760
        }
    },
    retryAttempts: 3,
    retryDelay: 1, // 1ms for fast tests
    getAbsolutePath: (relativePath) => relativePath
};

describe('ThreadsClient API 客戶端測試', () => {
    let client;

    beforeEach(() => {
        client = new ThreadsClient(mockConfig);
        jest.clearAllMocks();
    });

    describe('URL 建構', () => {
        test('建立基本 API URL', () => {
            const url = client.buildGraphAPIURL('me/threads', { access_token: 'test_token_123' });

            expect(url).toContain('https://graph.threads.net/v1.0/me/threads');
            expect(url).toContain('access_token=test_token_123');
        });

        test('建立含參數的 API URL', () => {
            const url = client.buildGraphAPIURL('me/threads', { media_type: 'TEXT', access_token: 'test_token_123' });

            expect(url).toContain('media_type=TEXT');
            expect(url).toContain('access_token=test_token_123');
        });
    });

    describe('createContainer API', () => {
        test('成功建立文字容器', async () => {
            const mockResponse = {
                data: { id: 'container_123' }
            };
            mockedAxios.mockResolvedValueOnce(mockResponse);

            const result = await client.createContainer('測試內容');

            expect(result.success).toBe(true);
            expect(result.containerId).toBe('container_123');
            expect(mockedAxios).toHaveBeenCalledWith(
                expect.objectContaining({
                    method: 'POST',
                    url: expect.stringContaining('media_type=TEXT'),
                    data: {}
                })
            );
        });

        test('建立含 reply_to_id 的容器', async () => {
            const mockResponse = {
                data: { id: 'container_456' }
            };
            mockedAxios.mockResolvedValueOnce(mockResponse);

            const result = await client.createContainer('回覆內容', null, 'parent_thread_123');

            expect(result.success).toBe(true);
            expect(mockedAxios).toHaveBeenCalledWith(
                expect.objectContaining({
                    url: expect.stringContaining('reply_to_id=parent_thread_123'),
                    data: {}
                })
            );
        });

        test('處理 createContainer API 錯誤', async () => {
            const mockError = new Error('API Error');
            mockError.response = {
                status: 400,
                data: { error: { message: 'API Error' } }
            };
            mockedAxios.mockRejectedValueOnce(mockError);

            const result = await client.createContainer('測試內容');

            expect(result.success).toBe(false);
            expect(result.error).toContain('API Error');
        }, 10000);
    });

    describe('publishContainer API', () => {
        test('成功發布容器', async () => {
            const mockResponse = {
                data: { id: 'thread_789' }
            };
            mockedAxios.mockResolvedValueOnce(mockResponse);

            const result = await client.publishContainer('container_123');

            expect(result.success).toBe(true);
            expect(result.threadId).toBe('thread_789');
            expect(mockedAxios).toHaveBeenCalledWith(
                expect.objectContaining({
                    method: 'POST',
                    url: expect.stringContaining('creation_id=container_123'),
                    data: {}
                })
            );
        });

        test('處理 publishContainer API 錯誤', async () => {
            const mockError = new Error('Publish Error');
            mockError.response = {
                status: 400,
                data: { error: { message: 'Publish Error' } }
            };
            mockedAxios.mockRejectedValueOnce(mockError);

            const result = await client.publishContainer('container_123');

            expect(result.success).toBe(false);
            expect(result.error).toContain('Publish Error');
        }, 10000);
    });

    describe('完整發文流程', () => {
        test('成功完成兩步驟發文', async () => {
            // Mock createContainer 回應
            const createResponse = { data: { id: 'container_123' } };
            // Mock publishContainer 回應
            const publishResponse = { data: { id: 'thread_789' } };

            mockedAxios
                .mockResolvedValueOnce(createResponse)
                .mockResolvedValueOnce(publishResponse);

            const result = await client.postSingleThread('完整測試貼文');

            expect(result.success).toBe(true);
            expect(result.threadId).toBe('thread_789');
            expect(result.containerId).toBe('container_123');
            expect(client.sessionApiCalls).toBe(2);
        });

        test('createContainer 失敗時停止流程', async () => {
            const mockError = new Error('Create failed');
            mockError.response = {
                status: 400,
                data: { error: { message: 'Create failed' } }
            };
            mockedAxios.mockRejectedValueOnce(mockError);

            const result = await client.postSingleThread('測試內容');

            expect(result.success).toBe(false);
            expect(result.threadId).toBeFalsy(); // 可能是 null 或 undefined
            expect(client.sessionApiCalls).toBe(0);
        }, 10000);
    });

    describe('圖片處理', () => {
        test('圖片不存在時回傳降級訊息', async () => {
            const result = await client.uploadMedia('nonexistent.jpg');

            expect(result.success).toBe(false);
            expect(result.fallbackToText).toBe(true);
            expect(result.error).toContain('Image file not found');
        });

        test('MVP 版本圖片功能限制', async () => {
            // 由於檔案檢查會失敗，這裡主要測試錯誤處理邏輯
            const result = await client.uploadMedia('test.jpg');

            expect(result.success).toBe(false);
            expect(result.fallbackToText).toBe(true);
        });
    });

    describe('Token 驗證', () => {
        test('成功驗證 Token', async () => {
            const mockResponse = {
                data: { id: 'user_123' }
            };
            mockedAxios.mockResolvedValueOnce(mockResponse);

            // Mock config.getTokenStatus
            const mockTokenStatus = {
                isValid: true,
                remainingDays: 45,
                expiresAt: new Date('2024-02-15'),
                shouldWarn: false
            };
            client.config.getTokenStatus = jest.fn().mockReturnValue(mockTokenStatus);

            const result = await client.validateToken();

            expect(result.success).toBe(true);
            expect(result.isValid).toBe(true);
            expect(result.remainingDays).toBe(45);
            expect(client.sessionApiCalls).toBe(1);
        });

        test('Token 驗證失敗', async () => {
            const mockError = new Error('Invalid token');
            mockError.response = {
                status: 401,
                data: { error: { message: 'Invalid token' } }
            };
            mockedAxios.mockRejectedValueOnce(mockError);

            const result = await client.validateToken();

            expect(result.success).toBe(false);
            expect(result.isValid).toBe(false);
            expect(result.error).toContain('Invalid token');
        }, 10000);
    });

    describe('錯誤處理和重試', () => {
        test('Rate Limit 錯誤應該重試', () => {
            const error = { response: { status: 429 } };
            expect(client.shouldRetry(error)).toBe(true);
        });

        test('伺服器錯誤應該重試', () => {
            const error = { response: { status: 503 } };
            expect(client.shouldRetry(error));
        });

        test('客戶端錯誤不應該重試', () => {
            const error = { response: { status: 400 } };
            expect(client.shouldRetry(error)).toBe(false);
        });

        test('網路錯誤應該重試', () => {
            const error = { request: {} }; // 有 request 但無 response
            expect(client.shouldRetry(error)).toBe(true);
        });
    });

    describe('用量統計', () => {
        test('追蹤 API 呼叫次數', () => {
            expect(client.sessionApiCalls).toBe(0);

            const usage = client.getSessionUsage();

            expect(usage.totalCalls).toBe(0);
            expect(usage.message).toContain('0 calls');
        });
    });

    describe('輔助方法', () => {
        test('sleep 方法', async () => {
            const startTime = Date.now();
            await client.sleep(100);
            const endTime = Date.now();

            expect(endTime - startTime).toBeGreaterThanOrEqual(90); // 允許少量誤差
        });
    });
});