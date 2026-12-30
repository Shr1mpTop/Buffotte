<template>
  <div class="auth-page">
    <div class="auth-panel">
      <header class="auth-brand">
        <div class="brand-mark">BUFFOTTE</div>
        <p class="brand-sub">行情追踪与交易记录工具</p>
      </header>
      <main class="auth-card">
        <h1 class="auth-title">注册</h1>
        <form class="auth-form" @submit.prevent="onRegister">
          <div class="form-group">
            <label class="form-label" for="register-username">用户名</label>
            <input id="register-username" v-model="form.username" class="form-input" type="text" placeholder="username" required autocomplete="username" />
          </div>
          <div class="form-group">
            <label class="form-label" for="register-email">邮箱地址</label>
            <input id="register-email" v-model="form.email" class="form-input" type="email" placeholder="user@example.com" required autocomplete="email" />
          </div>
          <div class="form-group">
            <label class="form-label" for="register-password">密码</label>
            <input id="register-password" v-model="form.password" class="form-input" type="password" placeholder="••••••••" required autocomplete="new-password" />
          </div>
          <button class="submit-btn" type="submit">创建账号</button>
        </form>
        <p class="auth-footer">
          <span class="hint">已有账号？</span>
          <router-link to="/login" class="link">立即登录</router-link>
        </p>
      </main>
    </div>
  </div>
</template>

<script>
import api from '../services/api'
import { useToast } from '../composables/useToast'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

export default {
  name: 'Register',
  setup() {
    const form = ref({ username: '', email: '', password: '' })
    const router = useRouter()
    const { success, error } = useToast()
    
    const onRegister = async () => {
      const res = await api.register({ username: form.value.username, email: form.value.email, password: form.value.password })
      if (res.success) { 
        success('注册成功')
        setTimeout(() => router.push('/login'), 500)
      }
      else { 
        let msg = res.error?.detail || res.error?.message || res.error || '注册失败'
        error(msg)
      }
    }
    return { form, onRegister }
  }
}
</script>

<style scoped>
/* 与登录共用同一认证版式：外层滚动、同宽、同左边、底部沿同一边缘 */
.auth-page {
  height: 100%;
  overflow-y: auto;
  display: flex;
  padding: 24px 16px;
  background: var(--bg);
}

.auth-panel {
  margin: auto;
  width: 100%;
  max-width: 420px;
  animation: panel-in 0.24s ease;
}

@keyframes panel-in {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.auth-brand {
  margin-bottom: 24px;
}

.brand-mark {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 0.22em;
  color: var(--ink);
}

.brand-sub {
  margin: 8px 0 0;
  font-size: 13px;
  color: var(--secondary);
}

.auth-card {
  background: var(--surface);
  border: 1px solid var(--control-line);
  border-radius: 12px;
  padding: 24px 20px;
}

.auth-title {
  margin: 0 0 20px;
  font-size: 24px;
  line-height: 1.1;
  font-weight: 600;
  color: var(--ink);
}

.auth-form {
  margin: 0;
}

.form-group {
  margin-bottom: 16px;
}

.form-label {
  display: block;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 500;
  color: var(--secondary);
}

.form-input {
  width: 100%;
  padding: 11px 14px;
  background: var(--bg);
  border: 1px solid var(--control-line);
  border-radius: 8px;
  color: var(--ink);
  font-family: inherit;
  font-size: 16px; /* 触屏输入 ≥16px */
  caret-color: var(--accent);
  transition: border-color 0.15s ease;
}

.form-input:hover {
  border-color: var(--secondary);
}

.form-input:focus {
  outline: 2px solid var(--focus);
  outline-offset: 2px;
  border-color: var(--accent);
}

.form-input::placeholder {
  color: var(--muted);
}

/* 本页自动填充与输入底色一致 */
.form-input:-webkit-autofill,
.form-input:-webkit-autofill:hover,
.form-input:-webkit-autofill:focus {
  -webkit-text-fill-color: var(--ink);
  -webkit-box-shadow: 0 0 0 1000px var(--bg) inset;
}

.submit-btn {
  width: 100%;
  min-height: 44px;
  padding: 12px 16px;
  margin-top: 8px;
  background: var(--accent);
  color: var(--bg);
  border: none;
  border-radius: 8px;
  font-weight: 600;
  font-size: 16px;
  font-family: inherit;
  cursor: pointer;
  transition: filter 0.15s ease;
}

.submit-btn:hover {
  filter: brightness(1.08);
}

.submit-btn:active {
  filter: brightness(0.88);
}

.auth-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 16px 0 0;
}

.hint {
  font-size: 13px;
  color: var(--secondary);
}

/* 互跳按钮 44px 实际热区 */
.link {
  display: inline-flex;
  align-items: center;
  min-height: 44px;
  padding: 0 12px;
  color: var(--accent);
  font-weight: 500;
  font-size: 14px;
  text-decoration: none;
  border-radius: 8px;
}

.link:hover {
  text-decoration: underline;
}

/* 320 短屏 12px 外沿 */
@media (max-width: 479px) {
  .auth-page {
    padding: 12px;
  }

  .auth-card {
    padding: 20px 16px;
  }
}
</style>
