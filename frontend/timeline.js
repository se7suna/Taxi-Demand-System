var API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000/api';

let selectedTimeRange = null;
let maxDemandHourTripCount = null;
window.maxDemandHourTripCount = null;

function calculateTimelineTimeRange(hours = 24) {
    const now = new Date();
    const currentYear = now.getFullYear();
    const currentMonth = now.getMonth();
    const currentDay = now.getDate();
    const currentHour = now.getHours();
    const currentMinute = now.getMinutes();
    const lastYear = currentYear - 1;
    const endTime = new Date(lastYear, currentMonth, currentDay, currentHour, currentMinute, 0);
    const startTime = new Date(endTime);
    startTime.setHours(startTime.getHours() - hours);
    
    return {
        start: startTime,
        end: endTime
    };
}

function formatDateTime(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    const seconds = String(date.getSeconds()).padStart(2, '0');
    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
}

window.loadTimeline = async function loadTimeline() {
    const container = document.getElementById('timelineBars');
    if (!container) return;
    
    container.innerHTML = '<div class="loading">加载中...</div>';
    
    try {
        const timeRange = calculateTimelineTimeRange(24);
        const startTimeStr = formatDateTime(timeRange.start);
        const endTimeStr = formatDateTime(timeRange.end);
        const url = `${API_BASE_URL}/timeline?start_time=${encodeURIComponent(startTimeStr)}&end_time=${encodeURIComponent(endTimeStr)}`;
        const response = await fetch(url);
        const result = await response.json();
        
        if (result.status === 'success') {
            if (result.data && result.data.length > 0) {
                const maxDemandItem = result.data.reduce((max, item) => {
                    return (item.demand_index || 0) > (max.demand_index || 0) ? item : max;
                }, result.data[0]);
                
                maxDemandHourTripCount = maxDemandItem.trip_count || null;
                window.maxDemandHourTripCount = maxDemandHourTripCount;
            }
            
            renderTimelineHorizontal(result.data);
            if (typeof window.updateStatus === 'function') {
                window.updateStatus(`时间轴数据加载成功，共 ${result.count} 个时间点`, 'success');
            }
        } else {
            throw new Error(result.message || '加载失败');
        }
    } catch (error) {
        console.error('加载时间轴数据失败:', error);
        container.innerHTML = `<div class="status error">加载失败: ${error.message}</div>`;
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('时间轴数据加载失败', 'error');
        }
    }
}

function renderTimelineHorizontal(data) {
    const container = document.getElementById('timelineBars');
    if (!container) return;
    
    if (!data || data.length === 0) {
        container.innerHTML = '<div class="status info">暂无数据</div>';
        return;
    }
    
    const maxDemand = Math.max(...data.map(d => d.demand_index || 0));
    const minDemand = Math.min(...data.map(d => d.demand_index || 0));
    const range = maxDemand - minDemand || 1;
    let html = '';
    
    data.forEach((item, index) => {
        const heightPercent = ((item.demand_index - minDemand) / range) * 100;
        const height = Math.max((heightPercent / 100) * 180, 10);
        const tripCount = item.trip_count || 0;
        const color = getDemandColorByTripCount(tripCount, maxDemandHourTripCount);
        const hour = item.hour_of_day;
        const timeLabel = `${String(hour).padStart(2, '0')}:00`;
        
        html += `
            <div class="timeline-bar-item" 
                 onclick="selectTimeSlot('${item.slot_start}', '${item.slot_end}')"
                 onmouseover="showTimelineTooltip(event, ${item.demand_index.toFixed(2)}, ${item.trip_count}, '${timeLabel}')"
                 onmouseout="hideTimelineTooltip()"
                 title="${timeLabel} - 需求指数: ${item.demand_index.toFixed(2)}">
                <div class="timeline-bar" 
                     style="background: ${color}; height: ${height}px; min-height: 10px;"
                     data-hour="${hour}"
                     data-demand="${item.demand_index}">
                </div>
                <div class="timeline-label">${timeLabel}</div>
                <div class="timeline-value">${item.demand_index.toFixed(1)}</div>
            </div>
        `;
    });
    
    container.innerHTML = html;
    
    const bars = container.querySelectorAll('.timeline-bar');
    bars.forEach(bar => {
        bar.addEventListener('mouseenter', function() {
            this.style.opacity = '0.8';
            this.style.transform = 'scaleY(1.1)';
        });
        bar.addEventListener('mouseleave', function() {
            this.style.opacity = '1';
            this.style.transform = 'scaleY(1)';
        });
    });
    
    if (data.length > 0) {
        setTimeout(() => {
            container.scrollLeft = container.scrollWidth;
        }, 100);
    }
}

function getDemandColorByTripCount(tripCount, normalizationBase) {
    if (!normalizationBase || normalizationBase <= 0) {
        return '#9e9e9e';
    }
    
    const normalized = tripCount / normalizationBase;
    
    if (normalized >= 1.0) {
        return '#8b0000';
    }
    
    if (normalized >= 0.9) {
        return '#c62828';
    } else if (normalized >= 0.8) {
        return '#d32f2f';
    } else if (normalized >= 0.7) {
        return '#e53935';
    } else if (normalized >= 0.6) {
        return '#f44336';
    } else if (normalized >= 0.5) {
        return '#ff5722';
    } else if (normalized >= 0.4) {
        return '#ff6f00';
    } else if (normalized >= 0.3) {
        return '#ff9800';
    } else if (normalized >= 0.2) {
        return '#ffb300';
    } else if (normalized >= 0.1) {
        return '#fdd835';
    } else if (normalized >= 0.05) {
        return '#9ccc65';
    } else {
        return '#bdde98ff';
    }
}

function selectTimeSlot(startTime, endTime) {
    selectedTimeRange = { start: startTime, end: endTime };
    
    if (startTime) {
        const start = new Date(startTime);
        const startHour = start.getHours();
        document.getElementById('startTime').value = `${String(startHour).padStart(2, '0')}:00`;
        document.getElementById('endTime').value = `${String(startHour).padStart(2, '0')}:59`;
        document.getElementById('slotType').value = '';
        
        if (typeof window.updateStatus === 'function') {
            const startTimeStr = document.getElementById('startTime').value;
            const endTimeStr = document.getElementById('endTime').value;
            window.updateStatus(`已选择时间段: ${startTimeStr} 至 ${endTimeStr}`, 'success');
        }
        
        queryHeatmap();
    }
}

function formatTime(date) {
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${hours}:${minutes}`;
}

function showTimelineTooltip(event, demandIndex, tripCount, time) {
    let tooltip = document.getElementById('timelineTooltip');
    if (!tooltip) {
        const tooltipEl = document.createElement('div');
        tooltipEl.id = 'timelineTooltip';
        tooltipEl.style.cssText = `
            position: absolute;
            background: rgba(0, 0, 0, 0.85);
            color: white;
            padding: 10px 14px;
            border-radius: 6px;
            font-size: 12px;
            pointer-events: none;
            display: none;
            z-index: 2000;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.3);
            white-space: nowrap;
        `;
        document.body.appendChild(tooltipEl);
        tooltip = tooltipEl;
    }
    
    tooltip.innerHTML = `<strong>${time}</strong><br>需求指数: ${demandIndex.toFixed(2)}<br>行程数: ${tripCount}`;
    tooltip.style.display = 'block';
    const tooltipWidth = 120;
    const tooltipHeight = 60;
    let left = event.pageX - tooltipWidth / 2;
    let top = event.pageY - tooltipHeight - 10;
    
    if (left < 10) left = 10;
    if (left + tooltipWidth > window.innerWidth - 10) {
        left = window.innerWidth - tooltipWidth - 10;
    }
    if (top < 10) {
        top = event.pageY + 20;
    }
    
    tooltip.style.left = left + 'px';
    tooltip.style.top = top + 'px';
}

function hideTimelineTooltip() {
    const tooltip = document.getElementById('timelineTooltip');
    if (tooltip) {
        tooltip.style.display = 'none';
    }
}
