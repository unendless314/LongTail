const FileParser = require('../src/fileParser');
const path = require('path');
const fs = require('fs');
const os = require('os');

// Mock 配置
const mockConfig = {
    settings: {
        paths: {
            images: 'images'
        },
        limits: {
            max_content_length: 500,
            supported_image_formats: ['jpg', 'jpeg', 'png', 'gif', 'webp'],
            max_image_size: 10485760
        }
    },
    getAbsolutePath: (relativePath) => path.join(process.cwd(), relativePath)
};

describe('FileParser 檔案解析模組測試', () => {
    let parser;
    let tempDir;

    beforeEach(() => {
        parser = new FileParser(mockConfig);
        tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'threads-test-'));
    });

    afterEach(() => {
        // 清理測試檔案
        if (fs.existsSync(tempDir)) {
            fs.rmSync(tempDir, { recursive: true, force: true });
        }
    });

    describe('CSV 檔案解析', () => {
        test('解析基本 CSV 檔案', async () => {
            const csvContent = 'content,image,time\n"測試貼文","",""';
            const csvPath = path.join(tempDir, 'test.csv');
            fs.writeFileSync(csvPath, csvContent);

            const result = await parser.parseCsv(csvPath);

            expect(result.success).toBe(true);
            expect(result.format).toBe('csv');
            expect(result.data).toHaveLength(1);
            expect(result.data[0]).toEqual({
                content: '測試貼文',
                image: '',
                time: ''
            });
        });

        test('解析含多列的 CSV 檔案', async () => {
            const futureTime1 = new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString().slice(0, 19); // 明天
            const futureTime2 = new Date(Date.now() + 25 * 60 * 60 * 1000).toISOString().slice(0, 19); // 明天+1小時
            const csvContent = `content,image,time
"第一則貼文","","${futureTime1}"
"第二則貼文","","${futureTime2}"`;
            const csvPath = path.join(tempDir, 'multi.csv');
            fs.writeFileSync(csvPath, csvContent);

            const result = await parser.parseCsv(csvPath);

            expect(result.success).toBe(true);
            expect(result.data).toHaveLength(2);
            expect(result.data[0].content).toBe('第一則貼文');
            expect(result.data[1].content).toBe('第二則貼文');
        });

        test('處理不存在的 CSV 檔案', async () => {
            const csvPath = path.join(tempDir, 'nonexistent.csv');

            await expect(parser.parseCsv(csvPath)).rejects.toThrow('CSV file not found');
        });
    });

    describe('JSON 檔案解析', () => {
        test('解析基本 JSON 檔案', async () => {
            const jsonContent = JSON.stringify([
                { content: '測試貼文', image: '', time: '' }
            ]);
            const jsonPath = path.join(tempDir, 'test.json');
            fs.writeFileSync(jsonPath, jsonContent);

            const result = await parser.parseJson(jsonPath);

            expect(result.success).toBe(true);
            expect(result.format).toBe('json');
            expect(result.data).toHaveLength(1);
            expect(result.data[0]).toEqual({
                content: '測試貼文',
                image: '',
                time: ''
            });
        });

        test('處理無效的 JSON 格式', async () => {
            const invalidJson = '{ invalid json content }';
            const jsonPath = path.join(tempDir, 'invalid.json');
            fs.writeFileSync(jsonPath, invalidJson);

            await expect(parser.parseJson(jsonPath)).rejects.toThrow('Invalid JSON format');
        });

        test('處理非陣列格式的 JSON', async () => {
            const jsonContent = JSON.stringify({ content: '測試' });
            const jsonPath = path.join(tempDir, 'object.json');
            fs.writeFileSync(jsonPath, jsonContent);

            await expect(parser.parseJson(jsonPath)).rejects.toThrow('JSON data must be an array');
        });
    });

    describe('資料驗證', () => {
        test('驗證有效的資料', () => {
            const futureTime = new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString().slice(0, 19);
            const validData = [
                { content: '有效的貼文內容', image: '', time: '' },
                { content: '另一則貼文', image: '', time: futureTime }
            ];

            const result = parser.validateData(validData);

            expect(result.success).toBe(true);
        });

        test('檢查空內容', () => {
            const invalidData = [
                { content: '', image: '', time: '' }
            ];

            const result = parser.validateData(invalidData);

            expect(result.success).toBe(false);
            expect(result.error).toContain('Empty \'content\' field');
        });

        test('檢查過長內容', () => {
            const longContent = 'x'.repeat(501); // 超過 500 字符限制
            const invalidData = [
                { content: longContent, image: '', time: '' }
            ];

            const result = parser.validateData(invalidData);

            expect(result.success).toBe(false);
            expect(result.error).toContain('Content too long');
        });

        test('檢查無效時間格式', () => {
            const invalidData = [
                { content: '測試貼文', image: '', time: '無效時間' }
            ];

            const result = parser.validateData(invalidData);

            expect(result.success).toBe(false);
            expect(result.error).toContain('Invalid time format');
        });
    });

    describe('檔案摘要', () => {
        test('生成檔案摘要資訊', () => {
            const parseResult = {
                success: true,
                data: [
                    { content: '立即發文', image: '', time: '' },
                    { content: '排程發文', image: 'test.jpg', time: '2024-01-01T10:00:00' },
                    { content: '另一則排程', image: '', time: '2024-01-01T11:00:00' }
                ],
                format: 'csv',
                fileName: 'test.csv',
                totalRows: 3
            };

            const summary = parser.getFileSummary(parseResult);

            expect(summary).toEqual({
                fileName: 'test.csv',
                format: 'csv',
                totalPosts: 3,
                postsWithImages: 1,
                postsWithSchedule: 2,
                postsImmediate: 1
            });
        });

        test('處理失敗解析結果', () => {
            const failedResult = { success: false };

            const summary = parser.getFileSummary(failedResult);

            expect(summary).toBeNull();
        });
    });

    describe('自動格式檢測', () => {
        test('根據副檔名選擇解析方法 - CSV', async () => {
            const csvContent = 'content,image,time\n"測試","",""';
            const csvPath = path.join(tempDir, 'auto.csv');
            fs.writeFileSync(csvPath, csvContent);

            const result = await parser.parseFile(csvPath);

            expect(result.success).toBe(true);
            expect(result.format).toBe('csv');
        });

        test('根據副檔名選擇解析方法 - JSON', async () => {
            const jsonContent = JSON.stringify([{ content: '測試', image: '', time: '' }]);
            const jsonPath = path.join(tempDir, 'auto.json');
            fs.writeFileSync(jsonPath, jsonContent);

            const result = await parser.parseFile(jsonPath);

            expect(result.success).toBe(true);
            expect(result.format).toBe('json');
        });

        test('處理不支援的檔案格式', async () => {
            const txtPath = path.join(tempDir, 'test.txt');
            fs.writeFileSync(txtPath, 'some content');

            await expect(parser.parseFile(txtPath)).rejects.toThrow('Unsupported file format');
        });
    });
});