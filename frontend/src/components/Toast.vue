<template>
  <Teleport to="body">
    <Transition name="toast">
      <div v-if="visible" class="toast-container" :class="type" :role="type === 'error' ? 'alert' : 'status'">
        <div class="toast-icon">{{ icon }}</div>
        <div class="toast-message">{{ message }}</div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, watch } from 'vue'

export default {
  name: 'Toast',
  props: {
    message: { type: String, default: '' },
    type: { type: String, default: 'success' }, // success, error, info
    duration: { type: Number, default: 2000 }
  },
  setup(props) {
    const visible = ref(false)
    const icon = ref('✓')

    watch(() => props.message, (newVal) => {
      if (newVal) {
        visible.value = true
        icon.value = props.type === 'success' ? '✓' : props.type === 'error' ? '✕' : 'ⓘ'
        setTimeout(() => {
          visible.value = false
        }, props.duration)
      }
    }, { immediate: true })

    return { visible, icon }
  }
}
</script>

<style scoped>
.toast-container {
  position: fixed;
  top: 24px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 20px;
  background: var(--raised);
  border: 1px solid var(--control-line);
  border-radius: 14px;
  color: var(--ink);
  font-family: var(--font-ui);
  font-size: 14px;
  z-index: 9999;
  box-shadow: 0 12px 36px rgb(0 0 0 / 28%);
}

.toast-container.success {
  border-color: var(--accent);
}

.toast-container.error {
  border-color: var(--danger);
  color: var(--danger);
}

.toast-container.info {
  border-color: var(--info);
  color: var(--info);
}

.toast-icon {
  font-size: 18px;
  font-weight: 700;
}

.toast-message {
  font-weight: 500;
}

.toast-enter-active,
.toast-leave-active {
  transition: all 0.3s ease;
}

.toast-enter-from {
  opacity: 0;
  transform: translateX(-50%) translateY(-20px);
}

.toast-leave-to {
  opacity: 0;
  transform: translateX(-50%) translateY(-20px);
}
</style>
