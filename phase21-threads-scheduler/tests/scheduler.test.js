const PostExecutor = require('../src/scheduler');
const moment = require('moment-timezone');

// Mock ThreadsClient
class MockThreadsClient {
    constructor() {
        this.sessionApiCalls = 0;
        this.shouldSucceed = true;
        this.mockResults = [];
        this.calls = [];
    }

    setMockResults(results) {
        this.mockResults = results;
    }

    async postSingleThread(content, imagePath = null, replyToId = null, options = {}) {
        this.sessionApiCalls++;
        this.calls.push({ content, imagePath, replyToId, options });

        if (this.mockResults.length > 0) {
            return this.mockResults.shift();
        }

        if (this.shouldSucceed) {
            return {
                success: true,
                threadId: `thread_${Date.now()}_${Math.random()}`,
                containerId: `container_${Date.now()}_${Math.random()}`,
                isAutoPublished: false,
                message: 'Thread posted successfully'
            };
        } else {
            return {
                success: false,
                error: 'Mock API Error',
                threadId: null,
                containerId: null,
                transient: false
            };
        }
    }

    getSessionUsage() {
        return {
            totalCalls: this.sessionApiCalls,
            message: `Session API usage: ${this.sessionApiCalls} calls`
        };
    }
}

// Mock 配置
const mockConfig = {
    timezone: 'Asia/Taipei',
    postInterval: 1, // 1 second for fast tests
    retryDelay: 0.01, // 0.01 seconds (10ms) for fast tests
    settings: {
        paths: {
            logs: 'logs'
        },
        logging: {
            auto_cleanup: false,
            retention_days: 7
        }
    },
    logLevel: 'info',
    getAbsolutePath: (relativePath) => relativePath
};

describe('PostExecutor 排程邏輯測試', () => {
    let executor;
    let mockClient;

    beforeEach(() => {
        mockClient = new MockThreadsClient();
        executor = new PostExecutor(mockClient, mockConfig);

        // Mock console.log to reduce test output noise
        jest.spyOn(console, 'log').mockImplementation(() => {});
        jest.spyOn(process.stdout, 'write').mockImplementation(() => {});
    });

    afterEach(() => {
        jest.restoreAllMocks();
    });

    describe('Thread reply chaining', () => {
        test('後續貼文串接到上一則發佈的 Thread', async () => {
            const posts = [
                { content: '第一則', time: '' },
                { content: '第二則', time: '' },
                { content: '第三則', time: '' }
            ];

            mockClient.setMockResults([
                { success: true, threadId: 'thread-1', containerId: null },
                { success: true, threadId: 'thread-2', containerId: null },
                { success: true, threadId: 'thread-3', containerId: null }
            ]);

            jest.spyOn(executor, 'waitForInterval').mockResolvedValue();

            const result = await executor.executeSingleFilePlan('posts.json', posts);

            expect(result.success).toBe(true);
            const replyTargets = mockClient.calls.map(call => call.replyToId);
            expect(replyTargets).toEqual([null, 'thread-1', 'thread-2']);
        });
    });

    describe('檔案排序邏輯', () => {
        test('立即執行檔案排在前面', () => {
            const filePlansDict = {
                'file1.csv': [{ content: '排程發文', time: '2024-01-01T10:00:00' }],
                'file2.csv': [{ content: '立即發文', time: '' }],
                'file3.csv': [{ content: '另一個立即', time: '' }]
            };

            const sorted = executor.sortFilesByPriority(filePlansDict);

            // 立即執行的檔案應該排在前面
            expect(sorted[0].isImmediate).toBe(true);
            expect(sorted[1].isImmediate).toBe(true);
            expect(sorted[2].isImmediate).toBe(false);
        });

        test('有時間的檔案按時間排序', () => {
            const now = new Date();
            const early = new Date(now.getTime() + 60 * 60 * 1000).toISOString(); // 1小時後
            const middle = new Date(now.getTime() + 120 * 60 * 1000).toISOString(); // 2小時後
            const late = new Date(now.getTime() + 180 * 60 * 1000).toISOString(); // 3小時後

            const filePlansDict = {
                'late.csv': [{ content: '晚發文', time: late }],
                'early.csv': [{ content: '早發文', time: early }],
                'middle.csv': [{ content: '中間發文', time: middle }]
            };

            const sorted = executor.sortFilesByPriority(filePlansDict);

            expect(sorted[0].filePath).toContain('early.csv');
            expect(sorted[1].filePath).toContain('middle.csv');
            expect(sorted[2].filePath).toContain('late.csv');
        });

        test('同時間檔案按檔名排序', () => {
            const sameTime = new Date(Date.now() + 60 * 60 * 1000).toISOString(); // 1小時後
            const filePlansDict = {
                'zebra.csv': [{ content: '測試', time: sameTime }],
                'alpha.csv': [{ content: '測試', time: sameTime }],
                'beta.csv': [{ content: '測試', time: sameTime }]
            };

            const sorted = executor.sortFilesByPriority(filePlansDict);

            expect(sorted[0].filePath).toContain('alpha.csv');
            expect(sorted[1].filePath).toContain('beta.csv');
            expect(sorted[2].filePath).toContain('zebra.csv');
        });
    });

    describe('時間有效性檢查', () => {
        test('未來時間視為有效', () => {
            const futureTime = moment().tz(mockConfig.timezone).add(1, 'hour').toISOString();

            const result = executor.checkTimeValidity(futureTime);

            expect(result.isValid).toBe(true);
            expect(result.isExpired).toBe(false);
        });

        test('過期時間標記為已過期', () => {
            const pastTime = moment().tz(mockConfig.timezone).subtract(1, 'hour').toISOString();

            const result = executor.checkTimeValidity(pastTime);

            expect(result.isValid).toBe(true);
            expect(result.isExpired).toBe(true);
            expect(result.shouldWarn).toBe(true);
        });

        test('跨日時間發出警告', () => {
            const nextDayTime = moment().tz(mockConfig.timezone).add(2, 'days').toISOString();

            const result = executor.checkTimeValidity(nextDayTime);

            expect(result.isValid).toBe(true);
            expect(result.shouldWarn).toBe(true);
            expect(result.message).toContain('跨日發文');
        });

        test('無效時間格式', () => {
            const result = executor.checkTimeValidity('invalid-time');

            expect(result.isValid).toBe(false);
            expect(result.message).toContain('無效的時間格式');
        });
    });

    describe('跨日發文檢測', () => {
        test('檢測跨日發文警告', () => {
            const today = moment().format('YYYY-MM-DDTHH:mm:ss');
            const tomorrow = moment().add(1, 'day').format('YYYY-MM-DDTHH:mm:ss');
            const dayAfter = moment().add(2, 'day').format('YYYY-MM-DDTHH:mm:ss');

            const posts = [
                { content: '今天', time: today },
                { content: '明天', time: tomorrow },
                { content: '後天', time: dayAfter }
            ];

            const warnings = executor.detectCrossDayPosts(posts);

            expect(warnings).toHaveLength(2);
            expect(warnings[0].message).toContain('跨日發文');
            expect(warnings[1].message).toContain('跨日發文');
        });

        test('同日發文無警告', () => {
            const sameDay = moment().format('YYYY-MM-DD');
            const posts = [
                { content: '早上', time: `${sameDay}T09:00:00` },
                { content: '中午', time: `${sameDay}T12:00:00` },
                { content: '晚上', time: `${sameDay}T18:00:00` }
            ];

            const warnings = executor.detectCrossDayPosts(posts);

            expect(warnings).toHaveLength(0);
        });
    });

    describe('單檔案執行邏輯', () => {

        test('成功執行單則貼文', async () => {
            const posts = [
                { content: '測試貼文', image: '', time: '' }
            ];

            // Mock 成功的 API 回應
            mockClient.setMockResults([
                { success: true, threadId: 'thread_123', containerId: 'container_123' }
            ]);

            const result = await executor.executeSingleFilePlan('test.csv', posts);

            expect(result.success).toBe(true);
            expect(result.failedPosts).toBe(0);
            expect(mockClient.sessionApiCalls).toBe(1);
        });

        test('連續發文自動串聯', async () => {
            const posts = [
                { content: '第一則', image: '', time: '' },
                { content: '第二則', image: '', time: '' },
                { content: '第三則', image: '', time: '' }
            ];

            // Mock 成功的 API 回應
            mockClient.setMockResults([
                { success: true, threadId: 'thread_1', containerId: 'container_1' },
                { success: true, threadId: 'thread_2', containerId: 'container_2' },
                { success: true, threadId: 'thread_3', containerId: 'container_3' }
            ]);

            // Mock postSingleThread 來驗證 replyToId 參數
            const originalMethod = mockClient.postSingleThread;
            const callHistory = [];
            mockClient.postSingleThread = async (content, imagePath, replyToId, options) => {
                callHistory.push({ content, imagePath, replyToId, options });
                return await originalMethod.call(mockClient, content, imagePath, replyToId, options);
            };

            const result = await executor.executeSingleFilePlan('thread.csv', posts);

            expect(result.success).toBe(true);
            expect(result.failedPosts).toBe(0);
            expect(callHistory).toHaveLength(3);
            expect(callHistory[0].replyToId).toBeNull(); // 第一則沒有 replyToId
            expect(callHistory[1].replyToId).toBe('thread_1'); // 第二則回覆第一則（主貼文）
            expect(callHistory[2].replyToId).toBe('thread_2'); // 第三則回覆第二則，維持順序
        }, 10000); // 10秒超時

        test('處理 API 失敗和重試', async () => {
            const posts = [
                { content: '會失敗的貼文', image: '', time: '' }
            ];

            // Mock 失敗的 API 回應
            mockClient.setMockResults([
                { success: false, error: 'API Error', threadId: null, containerId: null, transient: false }
            ]);

            // Mock retryFailedPost 方法
            executor.retryFailedPost = jest.fn().mockResolvedValue(null);

            const result = await executor.executeSingleFilePlan('fail.csv', posts);

            expect(result.success).toBe(false);
            expect(result.failedPosts).toBe(1);
            expect(executor.retryFailedPost).toHaveBeenCalledWith(
                posts[0], 1, null
            );
        });

        test('暫時性失敗不觸發重試', async () => {
            const posts = [
                { content: '暫時失敗貼文', image: '', time: '' }
            ];

            mockClient.setMockResults([
                {
                    success: false,
                    error: 'Thread readiness check failed',
                    threadId: 'thread_tmp',
                    containerId: 'container_tmp',
                    transient: true
                }
            ]);

            executor.retryFailedPost = jest.fn();

            const result = await executor.executeSingleFilePlan('transient.csv', posts);

            expect(result.success).toBe(false);
            expect(result.failedPosts).toBe(1);
            expect(executor.retryFailedPost).not.toHaveBeenCalled();
        });
    });

    describe('等待機制', () => {
        test('短時間間隔直接等待', async () => {
            const startTime = Date.now();

            await executor.waitForInterval(0.1); // 0.1 秒

            const endTime = Date.now();
            expect(endTime - startTime).toBeGreaterThanOrEqual(90); // 允許誤差
        });

        test('過期時間不等待', async () => {
            const pastTime = moment().tz(mockConfig.timezone).subtract(1, 'hour').toISOString();

            const startTime = Date.now();
            await executor.waitForScheduledTime(pastTime);
            const endTime = Date.now();

            expect(endTime - startTime).toBeLessThan(100); // 幾乎立即返回
        });
    });

    describe('執行統計', () => {
        test('計算執行統計', () => {
            const filePlansDict = {
                'file1.csv': [
                    { content: '立即', image: '', time: '' },
                    { content: '排程', image: 'test.jpg', time: '2024-01-01T10:00:00' }
                ],
                'file2.json': [
                    { content: '另一則', image: 'photo.png', time: '2024-01-01T11:00:00' }
                ]
            };

            const stats = executor.getExecutionStats(filePlansDict);

            expect(stats).toEqual({
                totalFiles: 2,
                totalPosts: 3,
                postsWithImages: 2,
                scheduledPosts: 2,
                immediatePosts: 1
            });
        });
    });

    describe('檔案計劃執行結果', () => {
        test('回傳每個檔案的成功狀態', async () => {
            const filePlansDict = {
                'a_success.csv': [
                    { content: '成功貼文', image: '', time: '' }
                ],
                'b_fail.csv': [
                    { content: '會失敗的貼文', image: '', time: '' }
                ]
            };

            mockClient.setMockResults([
                { success: true, threadId: 'thread_success', containerId: 'container_success' },
                { success: false, error: 'API Error', threadId: null }
            ]);

            jest.spyOn(executor, 'retryFailedPost').mockResolvedValue(null);
            jest.spyOn(executor, 'waitForInterval').mockResolvedValue(undefined);

            const results = await executor.executeFilePlans(filePlansDict);

            expect(results).toEqual([
                { filePath: 'a_success.csv', success: true, failedPosts: 0 },
                { filePath: 'b_fail.csv', success: false, failedPosts: 1 }
            ]);
        });
    });

    describe('重試機制', () => {
        test('重試失敗的貼文', async () => {
            const post = { content: '重試測試', image: '', time: '' };

            // Mock 第一次失敗，第二次成功
            mockClient.setMockResults([
                { success: false, error: 'First attempt failed' },
                { success: true, threadId: 'thread_retry', containerId: 'container_retry' }
            ]);

            const result = await executor.retryFailedPost(post, 1, 2);

            expect(result.success).toBe(true);
            expect(result.threadId).toBe('thread_retry');
            expect(mockClient.sessionApiCalls).toBe(2);
        }, 10000);

        test('重試次數耗盡後返回 null', async () => {
            const post = { content: '重試失敗', image: '', time: '' };

            // Mock 所有重試都失敗
            mockClient.setMockResults([
                { success: false, error: 'Retry 1 failed' },
                { success: false, error: 'Retry 2 failed' }
            ]);

            const result = await executor.retryFailedPost(post, 1, 2);

            expect(result).toBeNull();
            expect(mockClient.sessionApiCalls).toBe(2);
        }, 10000);
    });
});
