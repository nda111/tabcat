// What a group or folder holds, coming and going as it's unfolded and folded: it grows from nothing and shrinks back, what's
// below going along (1.x's fold). corecat's Grows does this too, but with a little room around what's in it (for focus rings),
// which would move 1.x's layout by a few pixels: a snug Grows is proposed to corecat (.claude/tasks/20_v2_motion_result.md).
import { useRef, type ReactNode } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { transitions, useStill } from '@corecat/ui/motion'

export function Folds({ open, children }: { open: boolean; children: ReactNode }) {
  const still = useStill()
  const box = useRef<HTMLDivElement | null>(null)
  // (clipped only on its way: once open, a ring or a drop line may reach past its edges)
  const clip = (on: boolean) => () => { if (box.current) box.current.style.overflow = on ? 'clip' : '' }
  return (
    <AnimatePresence initial={false}>
      {open && (
        <motion.div
          key="open" data-folds="" ref={(el) => { if (el && !box.current) el.style.overflow = 'clip'; box.current = el }}
          initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }}
          transition={still ? { duration: 0 } : transitions.panel} onAnimationStart={clip(true)} onAnimationComplete={clip(false)}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  )
}
