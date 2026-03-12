// 粒子动画效果实现

// 全局变量
let canvas, ctx;
let particles = [];
let mouse = { x: 0, y: 0 };
let animationId;

// 粒子配置（优化性能）
const PARTICLE_CONFIG = {
    count: 100, // 减少粒子数量，提高性能
    minSize: 1,
    maxSize: 2,
    minSpeed: 0.3,
    maxSpeed: 1.5,
    color1: '#00ffff', // 青色
    color2: '#9d00ff', // 紫色
    mouseRadius: 100, // 鼠标影响半径
    mouseForce: 0.5, // 鼠标影响力度
    connectionDistance: 120, // 减少连接距离，降低计算量
    connectionOpacity: 0.2 // 连接线透明度
};

// 初始化粒子动画
function initParticles() {
    // 初始化粒子动画
    // 获取Canvas元素
    canvas = document.getElementById('particle-canvas');
    ctx = canvas.getContext('2d');
    
    // 设置Canvas大小
    resizeCanvas();
    
    // 监听窗口大小变化
    window.addEventListener('resize', resizeCanvas);
    
    // 监听鼠标移动
    window.addEventListener('mousemove', handleMouseMove);
    
    // 创建粒子
    createParticles();
    
    // 开始动画循环
    animate();
}

// 调整Canvas大小
function resizeCanvas() {
    // 调整Canvas大小以适应窗口
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
}

// 处理鼠标移动
function handleMouseMove(event) {
    // 处理鼠标移动事件
    mouse.x = event.clientX;
    mouse.y = event.clientY;
}

// 粒子类
class Particle {
    // 粒子类
    
    constructor() {
        // 初始化粒子
        this.x = Math.random() * canvas.width;
        this.y = Math.random() * canvas.height;
        this.size = Math.random() * (PARTICLE_CONFIG.maxSize - PARTICLE_CONFIG.minSize) + PARTICLE_CONFIG.minSize;
        this.speedX = (Math.random() - 0.5) * PARTICLE_CONFIG.maxSpeed;
        this.speedY = (Math.random() - 0.5) * PARTICLE_CONFIG.maxSpeed;
        this.color = this.getRandomColor();
        this.opacity = Math.random() * 0.5 + 0.5;
    }
    
    getRandomColor() {
        // 获取随机颜色，在青色和紫色之间渐变
        const t = Math.random();
        const r1 = parseInt(PARTICLE_CONFIG.color1.slice(1, 3), 16);
        const g1 = parseInt(PARTICLE_CONFIG.color1.slice(3, 5), 16);
        const b1 = parseInt(PARTICLE_CONFIG.color1.slice(5, 7), 16);
        
        const r2 = parseInt(PARTICLE_CONFIG.color2.slice(1, 3), 16);
        const g2 = parseInt(PARTICLE_CONFIG.color2.slice(3, 5), 16);
        const b2 = parseInt(PARTICLE_CONFIG.color2.slice(5, 7), 16);
        
        const r = Math.round(r1 + (r2 - r1) * t);
        const g = Math.round(g1 + (g2 - g1) * t);
        const b = Math.round(b1 + (b2 - b1) * t);
        
        return `rgb(${r}, ${g}, ${b})`;
    }
    
    update() {
        // 更新粒子位置
        // 移动粒子
        this.x += this.speedX;
        this.y += this.speedY;
        
        // 边界检测
        if (this.x < 0 || this.x > canvas.width) {
            this.speedX *= -1;
        }
        if (this.y < 0 || this.y > canvas.height) {
            this.speedY *= -1;
        }
        
        // 鼠标交互
        this.handleMouseInteraction();
    }
    
    handleMouseInteraction() {
        // 处理鼠标与粒子的交互
        const dx = mouse.x - this.x;
        const dy = mouse.y - this.y;
        const distance = Math.sqrt(dx * dx + dy * dy);
        
        // 如果粒子在鼠标影响范围内
        if (distance < PARTICLE_CONFIG.mouseRadius) {
            // 计算鼠标对粒子的影响
            const force = (PARTICLE_CONFIG.mouseRadius - distance) / PARTICLE_CONFIG.mouseRadius;
            const angle = Math.atan2(dy, dx);
            
            // 粒子远离鼠标
            this.speedX -= Math.cos(angle) * force * PARTICLE_CONFIG.mouseForce;
            this.speedY -= Math.sin(angle) * force * PARTICLE_CONFIG.mouseForce;
            
            // 限制粒子速度
            const speed = Math.sqrt(this.speedX * this.speedX + this.speedY * this.speedY);
            if (speed > PARTICLE_CONFIG.maxSpeed) {
                this.speedX = (this.speedX / speed) * PARTICLE_CONFIG.maxSpeed;
                this.speedY = (this.speedY / speed) * PARTICLE_CONFIG.maxSpeed;
            }
        }
    }
    
    draw() {
        // 绘制粒子
        ctx.save();
        
        // 绘制粒子
        ctx.fillStyle = this.color;
        ctx.globalAlpha = this.opacity;
        ctx.beginPath();
        ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
        ctx.fill();
        
        ctx.restore();
    }
}

// 创建粒子
function createParticles() {
    // 创建粒子数组
    particles = [];
    
    for (let i = 0; i < PARTICLE_CONFIG.count; i++) {
        particles.push(new Particle());
    }
}

// 绘制粒子连接线
function drawConnections() {
    // 绘制粒子之间的连接线
    for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
            const dx = particles[i].x - particles[j].x;
            const dy = particles[i].y - particles[j].y;
            const distance = Math.sqrt(dx * dx + dy * dy);
            
            // 如果粒子距离在连接范围内
            if (distance < PARTICLE_CONFIG.connectionDistance) {
                // 计算连接线透明度
                const opacity = PARTICLE_CONFIG.connectionOpacity * (1 - distance / PARTICLE_CONFIG.connectionDistance);
                
                // 绘制连接线
                ctx.save();
                ctx.strokeStyle = `rgba(0, 255, 255, ${opacity})`;
                ctx.lineWidth = 0.5;
                ctx.beginPath();
                ctx.moveTo(particles[i].x, particles[i].y);
                ctx.lineTo(particles[j].x, particles[j].y);
                ctx.stroke();
                ctx.restore();
            }
        }
    }
}

// 动画循环
function animate() {
    // 动画循环
    // 清空Canvas
    ctx.fillStyle = 'rgba(10, 10, 15, 0.1)';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    // 更新和绘制粒子
    for (const particle of particles) {
        particle.update();
    }
    
    // 绘制连接线
    drawConnections();
    
    // 绘制粒子
    for (const particle of particles) {
        particle.draw();
    }
    
    // 继续动画循环
    animationId = requestAnimationFrame(animate);
}

// 停止粒子动画
function stopParticles() {
    // 停止粒子动画
    if (animationId) {
        cancelAnimationFrame(animationId);
        animationId = null;
    }
}

// 重新启动粒子动画
function restartParticles() {
    // 重新启动粒子动画
    stopParticles();
    initParticles();
}

// 导出函数（供其他模块使用）
window.initParticles = initParticles;
window.restartParticles = restartParticles;
window.stopParticles = stopParticles;
