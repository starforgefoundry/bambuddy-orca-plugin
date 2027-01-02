import { mount } from 'svelte'
import './app.css'
import App from './App.svelte'
import { Bridge, readBoot, removeOrcaDefaultStyles } from '$lib/bridge'

if (import.meta.env.DEV) await import('./dev/orca')

removeOrcaDefaultStyles()

export default mount(App, {
  target: document.getElementById('app')!,
  props: { boot: readBoot(), bridge: new Bridge(window.orca!) },
})
