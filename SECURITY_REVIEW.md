# Security Review

> Date: 2026-06-19
> Repository: GK0421/cogalpha-factor-mining-clean (new clean repo)
> Commit: c14fda0

## 1. 声明

本仓库是旧仓库 `GK0421/cogalpha-factor-mining` 的安全迁移版本。旧仓库的 git 历史中曾暴露两个 DeepSeek API Key，已确认污染。本仓库从源码重新导出，**不继承任何旧历史**，确保零密钥泄露。

## 2. 安全扫描命令与结果

### 2.1 工作区扫描
```bash
grep -r -n "sk-" --include="*.py" --include="*.md" --include="*.yaml" --include="*.yml" --include="*.j2" --include="*.txt" --include="*.toml" .
```
**结果**：仅 `prompts/agent_21_lv7_fusion.j2` 第14行包含英文提示词 "risk-adjusted momentum"，**非密钥**。

### 2.2 环境变量赋值扫描
```bash
grep -r -n "DEEPSEEK_API_KEY=" --include="*.py" --include="*.md" --include="*.yaml" --include="*.yml" .
```
**结果**：无发现。

### 2.3 敏感文件检查
```bash
ls .env        # 不存在
ls config.yaml # 不存在
ls .git        # 存在（但为新初始化，无旧历史）
```
**结果**：`.env` 和 `config.yaml` 不在源码中，用户使用时本地创建，不提交到 git。

## 3. 用户需完成的安全动作

### 3.1 作废旧 Key（必须）

旧仓库历史中暴露的 Key 必须到 DeepSeek 平台作废。操作步骤：
1. 登录 https://platform.deepseek.com
2. 进入 API Keys 页面
3. 删除旧仓库历史中暴露的 Key
4. 检查账户调用量和账单

### 3.2 新 Key 仅本地使用

1. 在 DeepSeek 平台生成新 Key
2. 写入本地 `.env` 文件（永不提交到 git）
3. 在 `config.yaml` 中使用 `${DEEPSEEK_API_KEY}` 占位符

## 4. 预防措施

- 所有 API Key 仅通过 `.env` 或环境变量注入
- 所有文档中提及 Key 时使用 `sk-REDACTED` 或 `${VAR}`
- 提交前运行 `git grep "sk-"` 检查
- `.gitignore` 已排除 `.env`、`config.yaml`、`*.key`、`results/`、`logs/`

## 5. 结论

- ✅ 当前仓库工作区：无真实 Key 残留
- ✅ 当前仓库历史：仅一个干净初始 commit，无泄露
- ⚠️ 用户动作：必须到 DeepSeek 平台作废旧 Key
- ✅ 新仓库安全状态：通过全部扫描
