import Ban from '@lucide/svelte/icons/ban'
import Building from '@lucide/svelte/icons/building-2'
import CircleCheck from '@lucide/svelte/icons/circle-check'
import CircleDashed from '@lucide/svelte/icons/circle-dashed'
import Clock from '@lucide/svelte/icons/clock'
import FileText from '@lucide/svelte/icons/file-text'
import Undo from '@lucide/svelte/icons/undo-2'
import type { Component } from 'svelte'
import type { PaymentStatus, Plate, Request } from './orion'

export type Tone = 'neutral' | 'info' | 'success' | 'warning' | 'danger'

export interface Status {
  label: string
  tone: Tone
  icon: Component
}

const PAYMENT: Record<PaymentStatus, Status> = {
  quote: { label: 'Quote Sent', tone: 'warning', icon: FileText },
  pending: { label: 'Unpaid', tone: 'warning', icon: Clock },
  processing: { label: 'Processing', tone: 'info', icon: Clock },
  paid: { label: 'Paid', tone: 'success', icon: CircleCheck },
  canceled: { label: 'Void', tone: 'danger', icon: Ban },
  refunded: { label: 'Refunded', tone: 'neutral', icon: Undo },
}

const PLATE: Record<Plate['status'], string> = {
  held: 'Held',
  check: 'Check printer',
  blocked: 'Failed',
  failed: 'Failed',
  stopped: 'Stopped',
  preparing: 'Preparing',
  printing: 'Printing',
  paused: 'Paused',
  queued: 'Queued',
  on_bed: 'On bed',
  done: 'Done',
  canceled: 'Canceled',
}

export function requestStatus(request: Request): Status {
  if (request.is_quote && !request.payment_status) return { label: 'Quote request', tone: 'info', icon: FileText }
  if (request.payer === 'organization') {
    return { label: `${request.organization_name ?? 'Organization'} pays`, tone: 'neutral', icon: Building }
  }
  if (!request.payment_status) return { label: 'No payment', tone: 'warning', icon: CircleDashed }
  return PAYMENT[request.payment_status]
}

export function plateStatus(plate: Plate): string {
  return PLATE[plate.status]
}
