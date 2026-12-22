import type { Register, ThemeSetArgs, ThemeStyle } from 'claude-code'

import { makeColors } from './make-colors.js'

// Traditional accents, each as [light, dark].
const PRESETS = {
  persimmon: ['#B5543A', '#CC6B50'],
  'ai-iro': ['#3B4A5A', '#7F93A8'],
  matcha: ['#5E6B3A', '#8E9B66'],
  fuji: ['#6E5A7E', '#9C88AC'],
} as const

type Preset = keyof typeof PRESETS

const HEX = /^#[0-9a-fA-F]{6}$/

/** The accent for each mode; a bad custom value falls back to persimmon. */
export function pickAccent(accent: unknown, customAccent: unknown): { light: string; dark: string; note?: string } {
  if (accent === 'custom') {
    if (typeof customAccent === 'string' && HEX.test(customAccent)) {
      return { light: customAccent, dark: customAccent }
    }
    return { ...toPair('persimmon'), note: `washi: custom accent "${String(customAccent)}" isn't six-digit hex; using persimmon.` }
  }
  return toPair(typeof accent === 'string' && accent in PRESETS ? (accent as Preset) : 'persimmon')
}

function toPair(preset: Preset) {
  const [light, dark] = PRESETS[preset]
  return { light, dark }
}

export function buildColors(accentLight: string, accentDark: string) {
  return makeColors({
    label: 'Washi',
    roles: { accent: accentLight, danger: '#A8402F', success: '#56763A', warning: '#9A6A22', pro: '#3B4A5A' },
    light: {
      gray: {
        anchors: {
          // The page is the darkest surface; cards sit a shade lighter.
          'surface-0': '#F4EDE0',
          'surface-1': '#F7F1E6',
          'surface-2': '#FAF6EE',
          'surface-3': '#FAF6EE',
          'text-primary': '#2B2724',
          'text-secondary': '#6B635A',
          'text-muted': '#6B635A',
        },
      },
    },
    dark: {
      roles: { accent: accentDark, pro: '#7F93A8', success: '#7A9A5C' },
      gray: {
        anchors: {
          'surface-0': '#1F1C1A',
          'surface-1': '#252220',
          'surface-2': '#2A2623',
          'surface-3': '#2C2825',
          'text-primary': '#E8DFCF',
          'text-secondary': '#BFB4A3',
          'text-muted': '#A69B8A',
        },
      },
    },
  })
}

// Serif reading type at about 1.7 line height, roomy boxes, 2-4pt corners, no shadows.
const STYLE: ThemeStyle = {
  Text: { fontFamily: ['serif'], fontSize: 16, lineHeight: 27 },
  Heading: { fontFamily: ['serif'], fontWeight: 'semibold', letterSpacing: 0.5 },
  UserMessage: {
    backgroundColor: 'surface-1',
    borderColor: 'border',
    borderWidth: 1,
    radius: 3,
    paddingX: 22,
    paddingY: 16,
    shadow: 'none',
  },
  AssistantMessage: { paddingX: 10, paddingY: 10, radius: 2, shadow: 'none' },
  ToolUse: { backgroundColor: 'surface-2', radius: 2, paddingX: 12, paddingY: 6, shadow: 'none' },
}

export const register: Register = (on, options) => {
  on('session.start', async ($, e, next) => {
    const accent = pickAccent(options.accent, options.customAccent)
    if (accent.note !== undefined) {
      $.ui.toast(accent.note)
    }

    const { theme, problems } = buildColors(accent.light, accent.dark)
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))
    if (unpainted !== undefined) {
      $.ui.toast(unpainted)
    }

    const look: ThemeSetArgs = { colors: theme }
    let set
    try {
      set = await $.theme.set({ ...look, style: STYLE })
    } catch (error) {
      // A build without `style`, or a value it refuses: keep the colors.
      $.ui.log(String(error))
      set = await $.theme.set(look)
    }
    if (!set.isDrawn) {
      $.ui.status(set.reason)
    }

    return next(e)
  })
}
