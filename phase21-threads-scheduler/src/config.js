const fs = require('fs');
const yaml = require('js-yaml');
const path = require('path');

class Config {
    constructor() {
        require('dotenv').config();
        this.accessToken = this.loadThreadsToken();
        this.settings = this.loadYamlConfig();
        this.nodeEnv = process.env.NODE_ENV || 'development';
    }

    loadThreadsToken() {
        const token = process.env.THREADS_ACCESS_TOKEN;
        const expiresIn = parseInt(process.env.TOKEN_EXPIRES_IN);
        const createdAt = process.env.TOKEN_CREATED_AT;

        if (!token) {
            throw new Error('THREADS_ACCESS_TOKEN environment variable is required');
        }
        if (!expiresIn) {
            throw new Error('TOKEN_EXPIRES_IN environment variable is required');
        }
        if (!createdAt) {
            throw new Error('TOKEN_CREATED_AT environment variable is required');
        }

        return {
            token: token,
            expiresIn: expiresIn,
            createdAt: createdAt
        };
    }

    loadYamlConfig() {
        const configPath = path.join(process.cwd(), 'config.yaml');

        if (!fs.existsSync(configPath)) {
            throw new Error(`Config file not found: ${configPath}`);
        }

        try {
            const fileContents = fs.readFileSync(configPath, 'utf8');
            return yaml.load(fileContents);
        } catch (error) {
            throw new Error(`Failed to parse config.yaml: ${error.message}`);
        }
    }

    validateConfig() {
        // 檢查必要配置是否存在
        const requiredSettings = ['paths', 'posting', 'threads_api', 'logging'];
        for (const setting of requiredSettings) {
            if (!this.settings[setting]) {
                throw new Error(`Required configuration section missing: ${setting}`);
            }
        }

        // 檢查 Token 基本格式
        if (typeof this.accessToken.token !== 'string' || this.accessToken.token.length < 10) {
            throw new Error('Invalid THREADS_ACCESS_TOKEN format');
        }

        if (!Number.isInteger(this.accessToken.expiresIn) || this.accessToken.expiresIn <= 0) {
            throw new Error('Invalid TOKEN_EXPIRES_IN: must be a positive integer');
        }

        // 檢查 Token 建立時間格式 (ISO 8601)
        const createdAtDate = new Date(this.accessToken.createdAt);
        if (isNaN(createdAtDate.getTime())) {
            throw new Error('Invalid TOKEN_CREATED_AT format: must be ISO 8601');
        }

        // 檢查必要路徑配置
        const requiredPaths = ['posts_csv', 'posts_json', 'images', 'logs', 'processed'];
        for (const pathKey of requiredPaths) {
            if (!this.settings.paths[pathKey]) {
                throw new Error(`Required path configuration missing: paths.${pathKey}`);
            }
        }

        // 檢查 API 配置
        if (!this.settings.threads_api.base_url) {
            throw new Error('Required configuration missing: threads_api.base_url');
        }
        if (!this.settings.threads_api.endpoints) {
            throw new Error('Required configuration missing: threads_api.endpoints');
        }

        return true;
    }

    getTokenStatus() {
        const now = new Date();
        const createdAt = new Date(this.accessToken.createdAt);
        const expiresAt = new Date(createdAt.getTime() + (this.accessToken.expiresIn * 1000));
        const remainingMs = expiresAt.getTime() - now.getTime();
        const remainingDays = Math.floor(remainingMs / (1000 * 60 * 60 * 24));

        const warnDays = this.settings.token?.warn_days_before_expire || 7;

        return {
            isValid: remainingMs > 0,
            expiresAt: expiresAt,
            remainingDays: remainingDays,
            shouldWarn: remainingDays <= warnDays && remainingDays > 0,
            isExpired: remainingMs <= 0
        };
    }

    getAbsolutePath(relativePath) {
        return path.resolve(process.cwd(), relativePath);
    }

    // 便捷方法取得常用配置
    get postInterval() {
        return this.settings.posting?.post_interval || 60;
    }

    get timezone() {
        return this.settings.posting?.timezone || 'Asia/Taipei';
    }

    get logLevel() {
        return process.env.LOG_LEVEL || this.settings.logging?.level || 'info';
    }

    get retryAttempts() {
        return this.settings.threads_api?.retry_attempts || 3;
    }

    get retryDelay() {
        return this.settings.threads_api?.retry_delay || 60;
    }
}

module.exports = Config;