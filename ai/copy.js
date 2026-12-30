document.querySelectorAll('button[data-copy]').forEach(button => {
  button.onclick = async () => {
    const kind = button.dataset.copy;
    const value = kind === 'url' ? 'https://raw.githubusercontent.com/mulan2022/ai-waiting-atlas/main/ai/study.md'
      : kind === 'mcp' ? document.getElementById('endpoint').textContent
      : [document.querySelector('h1'),...document.querySelector('article').children].map(p => p.innerText).join('\n\n');
    const status=document.getElementById('status');
    try {
      await navigator.clipboard.writeText(value);
      status.textContent = ({url:'阅读链接',mcp:'MCP 地址',text:'实验全文'})[kind]+'已复制。';
    } catch {
      const input=document.createElement('textarea');
      input.value=value; input.readOnly=true; input.setAttribute('aria-label','手动复制');
      status.replaceChildren('请手动复制以下内容。',input); input.select();
    }
  };
});
