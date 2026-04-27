# Gitea 部署方案文档

> 轻量级代码托管平台 - 四种部署方案详解

---

## 目录

- [方案一：个人用，不联网](#方案一个人用不联网)
- [方案二：团队用，局域网](#方案二团队用-局域网)
- [方案三：团队用，外网访问](#方案三团队用-外网访问)
- [方案四：低成本外网访问](#方案四低成本外网访问)
- [附录：常见问题](#附录常见问题)

---

## 环境要求

| 项目 | 最低要求 | 推荐配置 |
|------|----------|----------|
| CPU | 1 core | 2+ cores |
| 内存 | 512 MB | 2 GB+ |
| 磁盘 | 10 GB | 50 GB+ |
| 系统 | Windows/Mac/Linux | Windows/Mac/Linux |

---

## 方案一：个人用，不联网

### 场景说明
- ✅ 完全离线使用
- ✅ 仅本地电脑访问
- ✅ 数据完全私有

### 部署步骤

#### Windows 系统

**1. 下载 Gitea**

访问 https://dl.gitea.com/gitea/ 下载最新版本

```powershell
# 创建安装目录
New-Item -ItemType Directory -Path "D:\Gitea" -Force

# 下载 Gitea (假设下载到 Downloads)
# 解压到 D:\Gitea\gitea.exe
```

**2. 创建数据目录**

```powershell
New-Item -ItemType Directory -Path "D:\Gitea\data" -Force
New-Item -ItemType Directory -Path "D:\Gitea\repo" -Force
```

**3. 创建启动脚本**

创建文件 `D:\Gitea\start.bat`：

```batch
@echo off
cd /d D:\Gitea
set GITEA_WORK_DIR=D:\Gitea
set GITEA_CUSTOM=data
.\gitea.exe web --port 3000 --start费
pause
```

**4. 首次运行配置**

1. 双击运行 `start.bat`
2. 打开浏览器访问 http://localhost:3000
3. 首次访问会自动跳转到安装页面

**5. 初始化配置**

> ⚠️ **重要提示**：数据库用户名和密码是针对 PostgreSQL/MySQL 等数据库的。如果你使用 **SQLite3**，则不需要填写任何数据库用户名和密码！

**数据库类型选择**：

| 数据库 | 需要安装 | 用户名密码 | 适用场景 |
|--------|----------|------------|----------|
| **SQLite3** | ❌ 不需要 | ❌ 不需要 | 个人/小团队 ✅ 推荐 |
| PostgreSQL | ✅ 需要安装 | ✅ 需要创建 | 生产环境 |
| MySQL | ✅ 需要安装 | ✅ 需要创建 | 生产环境 |

**推荐配置（SQLite3）**：

| 配置项 | 推荐值 | 说明 |
|--------|--------|------|
| **Database Type** | **SQLite3** ✅ | 下拉选择，无需用户名密码 |
| Site Title | My Gitea | 网站标题 |
| Repository Root Path | D:\gitea\repo | 仓库存储路径 |
| Server Domain | localhost | 服务器域名 |
| HTTP Port | 4000 | HTTP 端口（自定义） |
| Log Path | D:\gitea\log | 日志路径 |

**管理员配置**：

| 配置项 | 推荐值 |
|--------|--------|
| 管理员账号 | 自定义用户名（如：admin） |
| 管理员密码 | 强密码 |

**操作步骤**：
1. 打开 http://localhost:4000
2. 首次访问会显示安装配置页面
3. 将 Database Type 改为 **SQLite3**（下拉选择）
4. 填写其他配置项
5. 设置管理员账号和密码
6. 点击「安装 Gitea」

#### Mac / Linux 系统

```bash
# 1. 下载二进制文件
wget -O gitea https://dl.gitea.com/gitea/latest/gitea-latest-linux-amd64
chmod +x gitea

# 2. 创建用户（推荐）
sudo useradd -m git
sudo mkdir -p /var/lib/gitea
sudo mkdir -p /etc/gitea

# 3. 移动文件
sudo mv gitea /usr/local/bin/gitea

# 4. 创建数据目录
sudo mkdir -p /var/lib/gitea/{data,log,repo}
sudo chown -R git:git /var/lib/gitea

# 5. 创建启动脚本
sudo nano /etc/systemd/system/gitea.service
```

**systemd 服务文件**：

```ini
[Unit]
Description=Gitea
After=network.target

[Service]
Type=simple
User=git
Group=git
WorkingDirectory=/var/lib/gitea
ExecStart=/usr/local/bin/gitea web --config /etc/gitea/app.ini
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# 6. 启动服务
sudo systemctl daemon-reload
sudo systemctl enable gitea
sudo systemctl start gitea

# 7. 访问
# 打开浏览器访问 http://localhost:3000
```

### 使用方法

```bash
# 在项目目录中初始化 Git
cd D:\Projects\MyGame
git init

# 关联本地 Gitea
git remote add origin http://localhost:3000/你的用户名/项目名.git

# 提交代码
git add .
git commit -m "Initial commit"
git push -u origin master
```

---

## 方案二：团队用，局域网

### 场景说明
- ✅ 团队成员在同一网络（家庭/办公室）
- ✅ 无需公网访问
- ⚠️ 路由器需要端口转发配置

### 部署架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Team PC 1  │────▶│  路由器     │◀────│  Team PC 2  │
└─────────────┘     │             │     └─────────────┘
                    │  port:3000  │
┌─────────────┐     │   forward   │     ┌─────────────┐
│ Gitea Server│◀────│             │────▶│  Team PC 3  │
│ (部署电脑)  │     └─────────────┘     └─────────────┘
└─────────────┘
```

### 部署步骤

#### 1. 在服务器电脑上部署 Gitea

同方案一的 Windows 或 Mac/Linux 部署步骤

#### 2. 查看服务器局域网 IP

**Windows:**
```powershell
ipconfig
# 找到 IPv4 地址，例如：192.168.1.100
```

**Mac/Linux:**
```bash
ifconfig | grep inet
# 找到 192.168.x.x 地址
```

#### 3. 配置路由器端口转发

> 不同路由器界面不同，此处以常见 TP-Link 为例

1. 浏览器访问路由器管理页面（通常是 http://192.168.1.1）
2. 登录管理员账号
3. 找到「转发规则」→「虚拟服务器」或「端口转发」
4. 添加规则：

| 配置项 | 值 |
|--------|-----|
| 服务端口 | 3000 |
| 内部端口 | 3000 |
| 内部 IP | 服务器 IP（如 192.168.1.100） |
| 协议 | TCP |
| 状态 | 启用 |

#### 4. 团队成员访问

```bash
# 成员在自己的电脑上
# 假设服务器 IP 是 192.168.1.100

git clone http://192.168.1.100:3000/用户名/项目名.git
```

或浏览器直接访问：`http://192.168.1.100:3000`

#### 5. 管理员初始化（可选）

如果需要管理员创建团队成员账号：
1. 用管理员账号登录
2. 进入「管理后台」
3. 添加团队成员

### 注意事项

| 问题 | 解决方案 |
|------|----------|
| 路由器重启后 IP 变了 | 在路由器设置静态 IP 分配 |
| 成员不在局域网 | 需要方案三或方案四 |
| 访问慢 | 检查路由器性能和网络带宽 |

---

## 方案三：团队用，外网访问

### 场景说明
- ✅ 任何有网络的地方都能访问
- ✅ 适合异地团队
- ⚠️ 需要云服务器（有成本）

### 部署架构

```
┌─────────────┐     Internet     ┌─────────────┐
│  团队成员 A  │◀───────────────▶│  云服务器    │
│  (北京)     │                 │  (阿里云等)  │
└─────────────┘                 │             │
                                 │  Gitea      │
┌─────────────┐                 │  Port:3000  │
│  团队成员 B  │◀───────────────▶│             │
│  (上海)     │                 └─────────────┘
└─────────────┘
```

### 云服务器推荐

| 云服务商 | 推荐配置 | 价格区间 |
|----------|----------|----------|
| 阿里云 ECS | 2核2G | ¥30-60/月 |
| 腾讯云 CVM | 2核2G | ¥30-50/月 |
| 华为云 ECS | 2核2G | ¥40-70/月 |
| AWS EC2 | t3.micro | $10-15/月 |

### 部署步骤

#### 1. 购买云服务器

以阿里云为例：
1. 访问 https://www.aliyun.com
2. 选择「云服务器 ECS」
3. 选择配置：
   - 地域：离团队近的地域
   - 系统：Ubuntu 22.04 LTS / CentOS 8
   - 规格：2核2G
   - 带宽：5Mbps
4. 设置root密码
5. 开放端口：3000, 22（SSH）

#### 2. 连接服务器

```bash
# Windows 用户使用 PowerShell 或下载 MobaXterm
ssh root@你的服务器IP

# 输入密码登录
```

#### 3. 安装 Gitea（Ubuntu/Debian）

```bash
# 1. 更新系统
apt update && apt upgrade -y

# 2. 安装必要软件
apt install -y wget curl git sqlite3

# 3. 创建 git 用户
adduser --system --shell /bin/bash --group --disabled-password --home /home/git git

# 4. 下载 Gitea
wget -O /tmp/gitea https://dl.gitea.com/gitea/latest/gitea-latest-linux-amd64
chmod +x /tmp/gitea
mv /tmp/gitea /usr/local/bin/gitea

# 5. 创建目录结构
mkdir -p /var/lib/gitea/{data,log,repo}
mkdir -p /etc/gitea
chown -R git:git /var/lib/gitea
chown -R git:git /usr/local/bin/gitea

# 6. 配置环境
nano /etc/systemd/system/gitea.service
```

#### 4. 配置 systemd 服务

```ini
[Unit]
Description=Gitea
After=network.target

[Service]
Type=simple
User=git
Group=git
WorkingDirectory=/var/lib/gitea
ExecStart=/usr/local/bin/gitea web --config /etc/gitea/app.ini
Restart=always
Environment=USER=git HOME=/home/git

[Install]
WantedBy=multi-user.target
```

```bash
# 7. 启动 Gitea
systemctl daemon-reload
systemctl enable gitea
systemctl start gitea

# 8. 检查状态
systemctl status gitea
```

#### 5. 配置防火墙

```bash
# 开放端口
ufw allow 22
ufw allow 3000
ufw enable
```

#### 6. Nginx 反向代理（可选但推荐）

```bash
# 1. 安装 Nginx
apt install -y nginx

# 2. 配置 Nginx
nano /etc/nginx/sites-available/gitea
```

```nginx
server {
    listen 80;
    server_name 你的域名或IP;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

```bash
# 3. 启用站点
ln -s /etc/nginx/sites-available/gitea /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx
```

#### 7. 访问配置

1. 打开浏览器访问 `http://你的服务器IP:3000`
2. 或如果配置了域名 `http://你的域名`
3. 首次访问自动跳转安装页面

**安装配置**：

| 配置项 | 推荐值 |
|--------|--------|
| 域名 | 你的域名或服务器IP |
| 数据库 | SQLite3（简单）或 MySQL/PostgreSQL（生产环境） |
| SSL/HTTPS | 可后续配置 Let's Encrypt |

#### 8. 配置域名（可选）

1. 购买域名
2. 添加 DNS A 记录指向服务器 IP
3. 后续可申请 Let's Encrypt 免费 SSL 证书

### 团队使用

```bash
# 团队成员克隆项目
git clone https://你的域名.com/用户名/项目名.git

# 或 IP 访问
git clone http://服务器IP:3000/用户名/项目名.git
```

---

## 方案四：低成本外网访问

### 场景说明
- ✅ 适合个人或小团队
- ✅ 无需购买云服务器
- ⚠️ 依赖内网穿透服务稳定性

### 推荐内网穿透工具

| 工具 | 免费额度 | 速度 | 稳定性 | 推荐度 |
|------|----------|------|--------|--------|
| **cpolar** | 1条隧道/3个端口 | 一般 | 较好 | ⭐⭐⭐⭐ |
| **ngrok** | 1条隧道 | 较好 | 好 | ⭐⭐⭐⭐ |
| **frp** | 完全免费 | 快 | 依赖服务器 | ⭐⭐⭐⭐⭐ |

### 方案 A：cpolar（简单易用）

#### 部署步骤

**1. 本地部署 Gitea（同方案一）**

确保 Gitea 正常运行在 http://localhost:3000

**2. 下载 cpolar**

```powershell
# Windows
# 访问 https://cpolar.com/download 下载 Windows 版本

# 解压到 D:\cpolar
```

**3. 注册账号**

访问 https://cpolar.com 注册免费账号

**4. 认证 token**

```powershell
# 登录 cpolar 后台，获取 Auth Token
# 在 cpolar.yml 中配置
D:\cpolar\cpolar.exe authtoken 你的TOKEN
```

**5. 启动隧道**

```powershell
# 进入 cpolar 目录
cd D:\cpolar

# 启动 Gitea 隧道（端口 3000）
.\cpolar.exe http 3000

# 会返回临时域名，例如：
# https://xxxxx.vip.cpolar.cn
```

**6. 使用**

团队成员访问 cpolar 返回的临时域名即可

#### 注意事项

| 问题 | 说明 |
|------|------|
| 临时域名 | 免费版每次重启会变，需重新分享 |
| 稳定性 | 免费版隧道可能断开，建议长期运行 |
| 付费升级 | 可购买固定域名套餐 |

---

### 方案 B：frp（完全免费，需自备服务器）

> 如果你有闲置的云服务器，推荐使用 frp

#### 架构图

```
┌─────────────┐              ┌─────────────┐              ┌─────────────┐
│  Gitea PC   │───frpc───▶  │  中转服务器  │◀───frpc───  │  团队成员   │
│ (内网)      │              │  (有公网IP)  │              │  (外网)     │
└─────────────┘              └─────────────┘              └─────────────┘
      Port 3000                    Port 7000                     Port 80
                              (frps 监听)                  (https/http)
```

#### 中转服务器配置（frps）

```bash
# 在有公网 IP 的服务器上

# 1. 下载 frp
wget https://github.com/fatedier/frp/releases/download/v0.58.0/frp_0.58.0_linux_amd64.tar.gz
tar -xzf frp_0.58.0_linux_amd64.tar.gz
cd frp_0.58.0_linux_amd64

# 2. 配置 frps.ini
nano frps.ini
```

```ini
[common]
bind_port = 7000
# HTTP 端口
vhost_http_port = 80
# 认证
token = 设置一个强密码

# 面板（可选）
dashboard_port = 7500
dashboard_user = admin
dashboard_pwd = 设置密码
```

```bash
# 3. 启动 frps
./frps -c ./frps.ini
```

#### 本地 Gitea 电脑配置（frpc）

**Windows:**

1. 下载 frp Windows 版本
2. 配置 frpc.ini

```ini
[common]
server_addr = 你的中转服务器IP
server_port = 7000
token = 你设置的密码

[gitea]
type = http
local_ip = 127.0.0.1
local_port = 3000
custom_domains = 你的域名（可选）
```

3. 启动 frpc

```powershell
.\frpc.exe -c .\frpc.ini
```

#### 使用

团队成员通过 `http://中转服务器IP:80` 访问 Gitea

---

## 附录：常见问题

### Q1: Gitea 无法启动？

```bash
# 检查日志
journalctl -u gitea -n 50

# 检查端口占用
netstat -tlnp | grep 3000
# 或
lsof -i:3000

# 杀死占用进程或修改 Gitea 端口
```

### Q2: 如何迁移数据？

```bash
# 1. 备份数据目录
# Windows: D:\Gitea\data
# Linux: /var/lib/gitea/data

# 2. 打包
tar -czf gitea-backup.tar.gz /var/lib/gitea

# 3. 在新服务器解压
tar -xzf gitea-backup.tar.gz

# 4. 恢复后启动 Gitea
systemctl restart gitea
```

### Q3: 如何升级 Gitea？

```bash
# 1. 停止服务
systemctl stop gitea

# 2. 备份
cp /usr/local/bin/gitea /usr/local/bin/gitea.bak

# 3. 下载新版本
wget -O /usr/local/bin/gitea https://dl.gitea.com/gitea/latest/gitea-latest-linux-amd64

# 4. 赋予执行权限
chmod +x /usr/local/bin/gitea

# 5. 启动服务
systemctl start gitea

# 6. 检查版本
gitea --version
```

### Q4: 如何配置邮件通知？

在 Gitea 管理后台 → 系统设置 → 邮件通知：

| 配置项 | 示例值 |
|--------|--------|
| SMTP 主机 | smtp.example.com:587 |
| SMTP 用户 | noreply@example.com |
| SMTP 密码 | 你的密码 |
| 发件人 | Gitea <noreply@example.com> |

### Q5: Git 推送报权限错误？

```bash
# 1. 检查远程仓库 URL
git remote -v

# 2. 确保用户名正确
git remote set-url origin http://用户名:密码@服务器:端口/用户名/仓库名.git

# 3. 或使用 SSH 密钥
# 在 Gitea 设置中添加 SSH 公钥
ssh-keygen -t rsa -C "your_email@example.com"
cat ~/.ssh/id_rsa.pub
```

### Q6: 如何备份整个 Gitea？

```bash
# 备份脚本 - 建议定期执行
#!/bin/bash
DATE=$(date +%Y%m%d)
BACKUP_DIR=/backup/gitea
GITEA_DATA=/var/lib/gitea

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份数据
tar -czf $BACKUP_DIR/gitea-data-$DATE.tar.gz $GITEA_DATA

# 备份配置
cp /etc/gitea/app.ini $BACKUP_DIR/

# 保留最近30天的备份
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete

echo "备份完成: $BACKUP_DIR/gitea-data-$DATE.tar.gz"
```

---

## 快速导航

| 需求 | 推荐方案 |
|------|----------|
| 个人代码管理，完全离线 | [方案一](#方案一个人用不联网) |
| 家庭/办公室小团队 | [方案二](#方案二团队用-局域网) |
| 异地团队，需要稳定 | [方案三](#方案三团队用-外网访问) |
| 低成本，偶尔外网访问 | [方案四](#方案四低成本外网访问) |

---

*文档更新时间：2026-04-26*
