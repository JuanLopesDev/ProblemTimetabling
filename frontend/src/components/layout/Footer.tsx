import { brand } from '../shared/brand'
export function Footer() {
  return (
    <footer>
      {brand.fullName} · {new Date().getFullYear()}{' '}
      <span>Planejamento com clareza</span>
      <small>{brand.author}</small>
    </footer>
  )
}
