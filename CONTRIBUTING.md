# 贡献指南 · Contributing

欢迎补充一个新学科的虚构案例，或修正一个可复现的误报。一个有用的例子是“改掉一条事实后，导师判断应该怎样变化”。参见[案例](examples/supervisor-review.md)。

- Issue 和 Pull Request 均公开。请自行构造最小例子，避免上传申请原件、截图、未发表研究、邀请链接或个人资料。删除姓名通常不足以匿名化一份真实申请。
- 流程改动放在对应的 `skills/study-abroad/references/` 文件。入口只保留路由和共通规则。具体院校的时效性规定请链接到适用轮次的官方来源。
- 更改提示词时同步更新 `docs/prompts.js` 和 `examples/prompts.md`。运行下面的测试，并在浏览器里检查中英文和窄屏显示。
- 本仓库采用 MIT 许可。仅贡献有权公开并按该许可发布的内容。

- 每份中文指南与 `references/en/` 下的同名文件一一对应。改动规则、命令或示例时，同步检查两种语言中的事实、权限、状态和文件名。

Keep each guide in `skills/study-abroad/references/` paired with the same filename under `references/en/`. Align evidence, permissions, status and commands across languages. Update `docs/prompts.js` and `examples/prompts.md` together when changing prompts.

Use a minimal fictional example with an expected result. Issues and pull requests are public. Keep personal records, unpublished research and third-party material out of the repository, including commit history. Add a regression test when fixing a script. For changes to guidance, explain which decision would change and why.

```bash
python3 -B -m unittest discover -s tests -v
```

可选用 Node.js 18+ 执行 `node --test tests/demo.test.js`，检查页面切换、双语提示词与分享链接。

With Node.js 18+ you can also run `node --test tests/demo.test.js` for offline language switching, prompt and sharing tests. Open `docs/index.html` directly to try the static site. No build step or API key is needed.
