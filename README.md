# Bros · 同伴

**一个主助手，多个项目和设备。** 在一个窗口跟伙伴聊天，把任务交给已登录订阅的电脑，离开网页后也能回来查看进度。项目可以是代码、研究或日常工作，无需绑定 Git 或 worktree。

[架构与开发路线](docs/架构与开发路线.md) · [验收场景](docs/验收场景.md) · [签名发布与更新](docs/发布与更新.md) · [下载](https://github.com/yyf0202/Bros/releases)

## Mac 一键常驻

已安装 Git、uv 且主机已有 SSH 密钥登录条件时，执行下列命令。

```sh
git clone https://github.com/yyf0202/Bros.git
cd Bros
./bros install --ssh
```

打开 [工作概览](http://127.0.0.1:48742/)。在「设备与订阅 → 接入设备」复制新 Mac 的安装命令，等终端提示后再输入一次性配对码。新机自动维护隧道，关闭终端后继续运行。仅在本机使用可省略 `--ssh`。同一可信局域网内可选 `./bros install --lan en0`，仅将加密节点入口绑定到该网卡。见 [Mac 多机接入、自动选机与维护](docs/Mac多机接入.md)。

## 前台运行方式

当前为单人自托管预览，面向 macOS 和 Linux。需要 Git、Python 3.11+ 和 [uv](https://docs.astral.sh/uv/)。网页无需构建。首次安装请从可信来源获取仓库和更新公钥。

```sh
git clone https://github.com/yyf0202/Bros.git
cd Bros
uv sync --locked
uv run --locked python bros.py --name "我的电脑" --node-port 48743
```

打开 [Bros](http://127.0.0.1:48742/)。启动器在前台运行，按 Ctrl+C 可退出。只在一台电脑上使用时可以省去 `--node-port 48743`。传入 `--no-update` 可停用启动器管理的自动更新。

1. 选「找阿禾」。默认的「离线整理」用于检查链路，会回显内容，不调用模型。
2. 点击输入框下的设备名，选这台电脑上的 Codex、Antigravity 或 Kimi Code，发出第一条真实问题。需要先在对应 CLI 登录。**通道可选仅代表版本和参数检查通过**，实际登录、模型权限和计费以当地工具为准。
3. 新建项目，把阿禾和老周加入。给项目记一条约定，在对话中开启记忆。打开对话设置选老周复核，这次会多用一次同通道调用。下一条消息默认独立回答。
4. 从项目树切回其他话题，或打开工作概览。点任务看领取、启动、答复和终态。可以停止，断线不会自动重跑已领取的请求。

## 当前能做什么

| 能力 | 0.2 的范围 |
| --- | --- |
| 工作区 | 新建及编辑伙伴和项目，按项目折叠对话，私聊可直接开始，搜索、筛选与运行轨迹 |
| 设备 | 一次性配对、在线状态、撤销接入、按设备和通道派发，支持固定订阅通道自动选机。每个 Worker 同时执行一项 |
| 订阅 | 本地 Codex、AGY、Kimi CLI 文本问答。手动读取 Codex 与 AGY 上报的额度，未知保持未知 |
| 长期记忆 | 手动保存和忘记，可选择全局、项目、伙伴、私聊或项目内某个伙伴。新开对话默认关闭 |
| 协作 | 用户点名一次复核，同设备同通道，最多两个运行。没有无人值守循环 |
| 更新 | GitHub Releases 签名包。网页等草稿与任务处理完再切换，Worker 空闲后独立验签重启 |

暂未开放项目文件读写、无人值守执行、自动记忆提炼、Gemini 网页深研和原生桌面安装包。AGY 通道与 Gemini 网页订阅分别处理。服务器和数据库目前手动升级。

## 手动添加节点（Linux 或自管隧道）

主机用上面的 `--node-port 48743` 启动。该附加入口只接受节点请求与签名更新通知。网页控制台仍在 48742。两者均只监听回环地址。

第二台机器先检出同一仓库并运行 `uv sync --locked`。用有权访问主机的 SSH 账号建立隧道，替换示例中的用户和主机名，保持终端开启。

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:48744:127.0.0.1:48743 user@hub
```

在主机网页「设备与订阅 → 接入设备」生成五分钟内有效的一次性配对码。在第二台电脑的 Bros 目录用另一个终端运行下列命令，按提示输入配对码。再次启动沿用原来的地址和目录，无需重新输入。

```sh
uv run --locked python -m worker --server http://127.0.0.1:48744 \
  --name "工作站" --state "$HOME/.bros/worker" --pair-stdin \
  --providers local,codex,agy,kimi --auto-update
```

只接入自己信任的机器。若 SSH 账号只用于节点，建议在主机限制其只能转发该节点端口，普通登录账号本身仍可能访问主机其他资源。要在自己的另一台可信电脑上使用完整控制台，可以为 48742 单独建立 SSH 本地转发。**控制台没有独立的账号登录，不要将它转发到公网或共享网络。**

## 通道、模型与费用

```sh
uv run --locked python -m worker --check --providers local,codex,agy,kimi
```

- 默认沿用各 CLI 的模型。显式指定模型时受设备白名单限制，例如启动时加 `--allow-model agy=gemini-4-carbon-high`，再在对话设置填同一个 ID。AGY 预置允许 `gemini-4-neon-high`。白名单不保证订阅有权调用。
- CLI 版本或参数不匹配时隐藏通道。Kimi 当前只启用通过文本模式验证的 2.10.0。CLI 可能在自己的配置中选用收费来源，请先核对登录及用量策略。
- 可在独立 Worker 上加 `--providers local,api --api-config /path/to/api.json`。配置文件权限为 `0600`，字段是 `endpoint`、`model`、`key`。支持 HTTPS 的 Chat Completions 完整地址，回环本地服务也可用 HTTP。密钥只保存在该设备，网页每次都要求确认。不会从失败的 CLI 自动转去 API。

## 数据与隐私

- 默认数据目录为 `~/.bros`。`server/bros.sqlite3` 存放对话和记忆，`worker/` 存放配对凭证和待交付回执。数据库未做应用层加密。请保护本机账号、磁盘和备份，不要分享整个目录。
- 消息、选定的记忆和对话上下文会发到所选设备及其模型服务。关闭长期记忆仍会带入同一负责人在该话题最近五轮成功问答。切换设备或通道也会带入。需要完全独立的上下文时新开对话并保持记忆关闭。
- 复核者收到这次问题和答复，答复里可能包含原先的上下文。忘记一条记忆不会抹去已生成的答复、模型服务端历史或备份。不要在消息中填写凭证。
- Worker 只接受文本任务，使用限定参数和临时目录。第三方 CLI 仍有自身的账号权限、会话保存与日志行为。对高敏感工作建议使用独立系统账号或隔离环境。

## 开发与验证

```sh
uv run --locked python -m pytest -q
node --test tests/test_client.cjs
uv run --locked python scripts/smoke.py
```

Node.js 22 可运行前端测试。默认测试在临时目录中进行，冒烟测试启动两个入口和两个独立 Worker，不调用真实模型。`scripts/smoke.py --live codex`、`--live agy` 或 `--live kimi` 会额外向选定 CLI 发送一次合成请求，可能消耗额度。

按 [MIT](LICENSE) 许可开源。内嵌 Lucide 图标的版权与许可声明保留在 [client/app.js](client/app.js) 中。
