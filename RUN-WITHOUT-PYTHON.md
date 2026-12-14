# 没有 Python 怎么跑这个项目

三种方式，按「省事程度」排序。

## 1. GitHub Codespaces（完全不用装东西，推荐）

仓库已带 `.devcontainer` 配置，会自动建虚拟环境、装依赖、写入种子数据、启动服务。

1. 打开 https://github.com/zhangxiang-Bilp/ecommerce-backend
2. 点右上绿色 **Code** → **Codespaces** 页签 → **Create codespace on main**
3. 等 1～2 分钟，右侧会自动弹出 8000 端口的预览页，把地址后面加上 `/docs` 就是 Swagger
4. 用完在左下角 Codespaces 菜单里 **Stop**（免费额度每月 60 核时，停掉不计费）

不需要本地命令行、不需要 Python。

## 2. Docker Desktop

装了 Docker 就能一行命令跑：

```bash
docker build -t shop-api .
docker run -p 8000:8000 shop-api
```

## 3. 本地装 Python（最持久）

- Windows：微软商店搜 `Python 3.12` 安装，或到 python.org 下载
- macOS：`brew install python@3.12`

装完在项目目录执行：

```bash
pip install -r requirements.txt
python -m seed
uvicorn app.main:app --reload
```

> Windows 上如果 `python` 不认，换成 `py -3`；`uvicorn` 不认，换成 `python -m uvicorn app.main:app --reload`。
