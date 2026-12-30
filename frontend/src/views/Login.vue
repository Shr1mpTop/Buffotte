<template>
  <div class="auth-page">
    <div class="auth-panel">
      <header class="auth-brand">
        <div class="brand-mark">BUFFOTTE</div>
        <p class="brand-sub">行情追踪与交易记录工具</p>
      </header>
      <main class="auth-card">
        <h1 class="auth-title">登录</h1>
        <form class="auth-form" @submit.prevent="onLogin">
          <div class="form-group">
            <label class="form-label" for="login-email">邮箱地址</label>
            <input id="login-email" v-model="form.email" class="form-input" type="email" placeholder="user@example.com" required autocomplete="email" />
          </div>
          <div class="form-group">
            <label class="form-label" for="login-password">密码</label>
            <input id="login-password" v-model="form.password" class="form-input" type="password" placeholder="••••••••" required autocomplete="current-password" />
          </div>
          <button class="submit-btn" type="submit">登录系统</button>
        </form>
        <p class="auth-footer">
          <span class="hint">没有账号？</span>
          <router-link to="/register" class="link">注册新账号</router-link>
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
  name: 'Login',
  setup() {
    const form = ref({ email: '', password: '' })
    const router = useRouter()
    const { success, error } = useToast()
    
    const onLogin = async () => {
      const res = await api.login(form.value)
      if (res.success) {
        localStorage.setItem('user', JSON.stringify(res.data.user));
        sessionStorage.setItem('firstLogin', 'true'); // 标记首次登录
        success('登录成功')
        setTimeout(() => router.push('/dashboard'), 500)
      } else {
        let msg = res.error?.detail || res.error?.message || res.error || '登录失败'
        error(msg)
      }
    }
    return { form, onLogin }
  }
}
</script>

<style scoped>
/* 认证外层自担滚动：根隐藏溢出时页面自身可纵滚，短屏从顶部自然排 */
.auth-page {
  height: 100%;
  overflow-y: auto;
  display: flex;
  padding: 24px 16px;
  background: var(--bg);
}

/* 可归零的自动外边距：空间充裕居中，高度不足归零上移 */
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
