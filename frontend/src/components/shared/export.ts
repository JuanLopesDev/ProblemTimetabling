/** CSV compatível com planilhas; texto do usuário nunca é interpretado como fórmula. */
export function encodeCsv(lines: string[][]): string {
  return lines.map(line => line.map(value => {
    const text = String(value)
    const safe = /^[\s]*[=+@-]/.test(text) ? `'${text}` : text
    return `"${safe.replaceAll('"', '""')}"`
  }).join(';')).join('\r\n')
}
