const fs = require('fs');
const path = require('path');
const csv = require('csv-parser');

class FileParser {
    constructor(config) {
        this.config = config;
        this.maxContentLength = config.settings.limits.max_content_length;
        this.supportedImageFormats = config.settings.limits.supported_image_formats;
    }

    async parseCsv(filePath) {
        return new Promise((resolve, reject) => {
            const results = [];

            if (!fs.existsSync(filePath)) {
                reject(new Error(`CSV file not found: ${filePath}`));
                return;
            }

            fs.createReadStream(filePath)
                .pipe(csv())
                .on('data', (row) => {
                    // 轉換為統一格式
                    const normalizedRow = this.normalizeRow(row);
                    results.push(normalizedRow);
                })
                .on('end', () => {
                    try {
                        // 驗證解析結果
                        const validationResult = this.validateData(results, filePath);
                        if (validationResult.success) {
                            resolve({
                                success: true,
                                data: results,
                                format: 'csv',
                                fileName: path.basename(filePath),
                                totalRows: results.length
                            });
                        } else {
                            reject(new Error(validationResult.error));
                        }
                    } catch (error) {
                        reject(new Error(`CSV validation error: ${error.message}`));
                    }
                })
                .on('error', (error) => {
                    reject(new Error(`CSV parsing error: ${error.message}`));
                });
        });
    }

    async parseJson(filePath) {
        try {
            if (!fs.existsSync(filePath)) {
                throw new Error(`JSON file not found: ${filePath}`);
            }

            const fileContent = fs.readFileSync(filePath, 'utf8');
            let jsonData;

            try {
                jsonData = JSON.parse(fileContent);
            } catch (parseError) {
                throw new Error(`Invalid JSON format: ${parseError.message}`);
            }

            // 確保資料是陣列格式
            if (!Array.isArray(jsonData)) {
                throw new Error('JSON data must be an array of objects');
            }

            // 轉換為統一格式
            const results = jsonData.map(row => this.normalizeRow(row));

            // 驗證解析結果
            const validationResult = this.validateData(results, filePath);
            if (!validationResult.success) {
                throw new Error(validationResult.error);
            }

            return {
                success: true,
                data: results,
                format: 'json',
                fileName: path.basename(filePath),
                totalRows: results.length
            };

        } catch (error) {
            throw new Error(`JSON parsing error: ${error.message}`);
        }
    }

    normalizeRow(row) {
        // 統一欄位名稱和格式
        return {
            content: this.cleanText(row.content || ''),
            image: this.cleanText(row.image || ''),
            time: this.cleanText(row.time || '')
        };
    }

    cleanText(text) {
        if (typeof text !== 'string') {
            return String(text || '');
        }
        return text.trim();
    }

    validateData(data, filePath = '') {
        try {
            if (!Array.isArray(data) || data.length === 0) {
                return {
                    success: false,
                    error: `Empty or invalid data array in ${filePath}`
                };
            }

            for (let i = 0; i < data.length; i++) {
                const row = data[i];
                const rowIndex = i + 1;

                // 檢查必要欄位
                const validationResult = this.validateRow(row, rowIndex, filePath);
                if (!validationResult.success) {
                    return validationResult;
                }
            }

            return { success: true };

        } catch (error) {
            return {
                success: false,
                error: `Validation error: ${error.message}`
            };
        }
    }

    validateRow(row, rowIndex, filePath) {
        // 檢查必要欄位存在
        if (!row.hasOwnProperty('content')) {
            return {
                success: false,
                error: `Missing 'content' field at row ${rowIndex} in ${filePath}`
            };
        }

        // 檢查 content 不能為空
        if (!row.content || row.content.length === 0) {
            return {
                success: false,
                error: `Empty 'content' field at row ${rowIndex} in ${filePath}`
            };
        }

        // 檢查內容長度限制
        if (row.content.length > this.maxContentLength) {
            return {
                success: false,
                error: `Content too long at row ${rowIndex} in ${filePath}: ${row.content.length} chars (max: ${this.maxContentLength})`
            };
        }

        // 檢查圖片欄位格式（如果存在且不為空）
        if (row.image && row.image.length > 0) {
            const imageValidation = this.validateImagePath(row.image, rowIndex, filePath);
            if (!imageValidation.success) {
                return imageValidation;
            }
        }

        // 檢查時間欄位格式（如果存在且不為空）
        if (row.time && row.time.length > 0) {
            const timeValidation = this.validateTimeFormat(row.time, rowIndex, filePath);
            if (!timeValidation.success) {
                return timeValidation;
            }
        }

        return { success: true };
    }

    validateImagePath(imagePath, rowIndex, filePath) {
        try {
            // 檢查檔案擴展名
            const extension = path.extname(imagePath).toLowerCase().slice(1);
            if (!this.supportedImageFormats.includes(extension)) {
                return {
                    success: false,
                    error: `Unsupported image format '${extension}' at row ${rowIndex} in ${filePath}. Supported: ${this.supportedImageFormats.join(', ')}`
                };
            }

            // 檢查檔案是否存在（基於 images 目錄）
            const fullImagePath = path.resolve(
                this.config.getAbsolutePath(this.config.settings.paths.images),
                imagePath
            );

            if (!fs.existsSync(fullImagePath)) {
                return {
                    success: false,
                    error: `Image file not found at row ${rowIndex} in ${filePath}: ${imagePath}`
                };
            }

            // 檢查檔案大小
            const stats = fs.statSync(fullImagePath);
            const maxSize = this.config.settings.limits.max_image_size;

            if (stats.size > maxSize) {
                return {
                    success: false,
                    error: `Image file too large at row ${rowIndex} in ${filePath}: ${stats.size} bytes (max: ${maxSize} bytes)`
                };
            }

            return { success: true };

        } catch (error) {
            return {
                success: false,
                error: `Image validation error at row ${rowIndex} in ${filePath}: ${error.message}`
            };
        }
    }

    validateTimeFormat(timeString, rowIndex, filePath) {
        try {
            // 支援 ISO 8601 格式: YYYY-MM-DDTHH:MM:SS 或 YYYY-MM-DDTHH:MM:SS.sssZ
            const date = new Date(timeString);

            if (isNaN(date.getTime())) {
                return {
                    success: false,
                    error: `Invalid time format at row ${rowIndex} in ${filePath}: '${timeString}'. Expected ISO 8601 format (e.g., '2024-01-01T10:00:00')`
                };
            }

            // 檢查是否為合理的時間範圍（不能是太久以前或太遠的未來）
            const now = new Date();
            const oneYearAgo = new Date(now.getTime() - (365 * 24 * 60 * 60 * 1000));
            const oneYearLater = new Date(now.getTime() + (365 * 24 * 60 * 60 * 1000));

            if (date < oneYearAgo || date > oneYearLater) {
                return {
                    success: false,
                    error: `Time out of reasonable range at row ${rowIndex} in ${filePath}: '${timeString}'. Should be within 1 year from now`
                };
            }

            return { success: true };

        } catch (error) {
            return {
                success: false,
                error: `Time validation error at row ${rowIndex} in ${filePath}: ${error.message}`
            };
        }
    }

    // 便捷方法：根據檔案擴展名自動選擇解析方法
    async parseFile(filePath) {
        const extension = path.extname(filePath).toLowerCase();

        switch (extension) {
            case '.csv':
                return await this.parseCsv(filePath);
            case '.json':
                return await this.parseJson(filePath);
            default:
                throw new Error(`Unsupported file format: ${extension}. Supported formats: .csv, .json`);
        }
    }

    // 取得檔案摘要資訊
    getFileSummary(parseResult) {
        if (!parseResult.success) {
            return null;
        }

        const data = parseResult.data;
        const summary = {
            fileName: parseResult.fileName,
            format: parseResult.format,
            totalPosts: parseResult.totalRows,
            postsWithImages: data.filter(row => row.image && row.image.length > 0).length,
            postsWithSchedule: data.filter(row => row.time && row.time.length > 0).length,
            postsImmediate: data.filter(row => !row.time || row.time.length === 0).length
        };

        return summary;
    }
}

module.exports = FileParser;