import { useState } from 'react';
import { Check, Copy } from 'lucide-react';
import { BOT_COMMANDS, type CommandCategory } from '../data/botData';

type FilterValue = 'all' | CommandCategory;

const FILTERS: { value: FilterValue; label: string }[] = [
  { value: 'all', label: 'すべて' },
  { value: 'playback', label: '再生・シーク' },
  { value: 'queue', label: 'キュー管理' },
  { value: 'info', label: '情報・ヘルプ' },
];

export function CommandReference() {
  const [filter, setFilter] = useState<FilterValue>('all');
  const [copiedCommand, setCopiedCommand] = useState<string | null>(null);

  const visibleCommands =
    filter === 'all'
      ? BOT_COMMANDS
      : BOT_COMMANDS.filter((cmd) => cmd.category === filter);

  const handleCopy = async (usage: string, name: string) => {
    try {
      await navigator.clipboard.writeText(usage);
      setCopiedCommand(name);
      window.setTimeout(() => {
        setCopiedCommand((current) => (current === name ? null : current));
      }, 1800);
    } catch {
      // クリップボードAPIが使えない環境では何もしない
    }
  };

  return (
    <div className="command-ref">
      <div className="command-toolbar">
        <div className="command-tabs" role="tablist" aria-label="コマンドカテゴリ">
          {FILTERS.map((item) => (
            <button
              key={item.value}
              type="button"
              role="tab"
              aria-selected={filter === item.value}
              className={`command-tab ${filter === item.value ? 'is-active' : ''}`}
              onClick={() => setFilter(item.value)}
            >
              {item.label}
            </button>
          ))}
        </div>
        <p className="command-prefix-note">
          プレフィックス: <code>t!</code>
        </p>
      </div>

      <div className="command-table-wrap">
        <table className="command-table">
          <thead>
            <tr>
              <th scope="col">コマンド</th>
              <th scope="col">省略形</th>
              <th scope="col">説明</th>
              <th scope="col" className="col-action">
                コピー
              </th>
            </tr>
          </thead>
          <tbody>
            {visibleCommands.map((cmd) => {
              const isCopied = copiedCommand === cmd.name;
              return (
                <tr key={cmd.name}>
                  <td className="col-cmd">
                    <code className="cmd-primary">{cmd.name}</code>
                    {cmd.args ? <code className="cmd-args"> {cmd.args}</code> : null}
                  </td>
                  <td className="col-alias">
                    <code>{cmd.alias}</code>
                  </td>
                  <td className="col-desc">{cmd.description}</td>
                  <td className="col-action">
                    <button
                      type="button"
                      className="copy-btn"
                      onClick={() => handleCopy(cmd.usage, cmd.name)}
                      aria-label={`${cmd.usage} をコピー`}
                      title="使用例をコピー"
                    >
                      {isCopied ? <Check size={15} /> : <Copy size={15} />}
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
