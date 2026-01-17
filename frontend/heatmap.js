var API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000/api';

let map = null;
let heatmapOverlay = null;
let heatmapInstance = null;
let currentPolygons = [];

window.HEATMAP_OFFSET = window.HEATMAP_OFFSET || {
    lng: -0.0450,  // 经度修正（正值向东，负值向西）
    lat: -0.0032   // 纬度修正（正值向北，负值向南）
};

function applyCoordinateOffset(lng, lat) {
    const offset = window.HEATMAP_OFFSET || { lng: 0.0, lat: 0.0 };
    return {
        lng: lng + (offset.lng || 0),
        lat: lat + (offset.lat || 0)
    };
}

window.initMap = function initMap() {
    if (typeof BMap === 'undefined') {
        console.error('百度地图API未加载，请检查API Key配置');
        const container = document.getElementById('mapContainer');
        if (container) {
            container.innerHTML = '<div class="status error">百度地图API未加载，请检查配置</div>';
        }
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('百度地图API未加载', 'error');
        }
        return;
    }
    
    if (typeof wgs84ToBd09 === 'undefined') {
        console.error('坐标转换函数未加载');
        const container = document.getElementById('mapContainer');
        if (container) {
            container.innerHTML = '<div class="status error">坐标转换函数未加载</div>';
        }
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('坐标转换函数未加载', 'error');
        }
        return;
    }
    
    try {
        map = new BMap.Map("mapContainer");
        const wgs84Point = { lng: -73.9850, lat: 40.7580 };
        const bd09Point = wgs84ToBd09(wgs84Point.lng, wgs84Point.lat);
        const point = new BMap.Point(bd09Point.lng, bd09Point.lat);
        map.centerAndZoom(point, 12);
        map.enableScrollWheelZoom(true);
        map.addControl(new BMap.NavigationControl());
        map.addControl(new BMap.ScaleControl());
        map.addControl(new BMap.OverviewMapControl());
        initHeatmap();
        
        console.log('百度地图初始化完成');
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('地图已加载', 'success');
        }
    } catch (error) {
        console.error('地图初始化失败:', error);
        const container = document.getElementById('mapContainer');
        if (container) {
            container.innerHTML = '<div class="status error">地图初始化失败: ' + error.message + '</div>';
        }
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('地图初始化失败: ' + error.message, 'error');
        }
    }
}

function initHeatmap() {
    if (typeof BMapLib === 'undefined' || !BMapLib.HeatmapOverlay) {
        console.warn('百度地图热力图库未加载，将使用多边形区域显示');
        return;
    }
    
    heatmapOverlay = new BMapLib.HeatmapOverlay({
        "radius": 20,
        "opacity": 0.6
    });
    
    map.addOverlay(heatmapOverlay);
    heatmapInstance = heatmapOverlay;
}

function calculateTimeRange(slotType, startTime, endTime) {
    const now = new Date();
    const currentYear = now.getFullYear();
    const currentMonth = now.getMonth();
    const currentDay = now.getDate();
    const currentHour = now.getHours();
    const currentMinute = now.getMinutes();
    const lastYear = currentYear - 1;
    let targetDate = new Date(lastYear, currentMonth, currentDay);
    let startHour = 0, startMin = 0, endHour = 0, endMin = 0;
    
    if (slotType) {
        const slotConfig = {
            'morning_rush': { start: 7, end: 9 },
            'evening_rush': { start: 17, end: 19 },
            'normal': { start: 9, end: 17 },
            'night': { start: 19, end: 23 }
        };
        
        const config = slotConfig[slotType];
        if (!config) {
            throw new Error('未知的时间段类型');
        }
        
        startHour = config.start;
        endHour = config.end;
        const currentTimeMinutes = currentHour * 60 + currentMinute;
        const startTimeMinutes = startHour * 60;
        if (currentTimeMinutes >= startTimeMinutes) {
            targetDate = new Date(lastYear, currentMonth, currentDay);
        } else {
            targetDate = new Date(lastYear, currentMonth, currentDay);
            targetDate.setDate(targetDate.getDate() - 1);
        }
    } else if (startTime && endTime) {
        const [startHourStr, startMinStr] = startTime.split(':');
        const [endHourStr, endMinStr] = endTime.split(':');
        startHour = parseInt(startHourStr);
        startMin = parseInt(startMinStr);
        endHour = parseInt(endHourStr);
        endMin = parseInt(endMinStr);
        const currentTimeMinutes = currentHour * 60 + currentMinute;
        const startTimeMinutes = startHour * 60 + startMin;
        if (currentTimeMinutes >= startTimeMinutes) {
            targetDate = new Date(lastYear, currentMonth, currentDay);
        } else {
            targetDate = new Date(lastYear, currentMonth, currentDay);
            targetDate.setDate(targetDate.getDate() - 1);
        }
    } else {
        throw new Error('请选择特别时间段或具体时间范围');
    }
    
    const startDateTime = new Date(targetDate);
    startDateTime.setHours(startHour, startMin, 0, 0);
    const endDateTime = new Date(targetDate);
    endDateTime.setHours(endHour, endMin, 0, 0);
    if (endHour < startHour || (endHour === startHour && endMin < startMin)) {
        endDateTime.setDate(endDateTime.getDate() + 1);
    }
    
    return {
        start: startDateTime,
        end: endDateTime
    };
}

window.queryHeatmap = async function queryHeatmap() {
    if (!map) {
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('地图未初始化，请等待地图加载完成', 'error');
        }
        return;
    }
    
    if (typeof window.updateStatus === 'function') {
        window.updateStatus('正在加载热力图数据...', 'info');
    }
    
    try {
        const slotType = document.getElementById('slotType')?.value || '';
        const startTime = document.getElementById('startTime')?.value || '';
        const endTime = document.getElementById('endTime')?.value || '';
        
        if (!slotType && (!startTime || !endTime)) {
            if (typeof window.updateStatus === 'function') {
                window.updateStatus('请选择时间段或输入时间范围', 'warning');
            }
            return;
        }
        
        const timeRange = calculateTimeRange(slotType, startTime, endTime);
        const startTimeStr = formatDateTime(timeRange.start);
        const endTimeStr = formatDateTime(timeRange.end);
        const url = `${API_BASE_URL}/heatmap?start_time=${encodeURIComponent(startTimeStr)}&end_time=${encodeURIComponent(endTimeStr)}`;
        
        const response = await fetch(url);
        if (!response.ok) {
            throw new Error(`HTTP错误: ${response.status} ${response.statusText}`);
        }
        
        const result = await response.json();
        if (result.status === 'success') {
            if (result.data && result.data.length > 0) {
                renderHeatmap(result.data);
            } else {
                if (typeof window.updateStatus === 'function') {
                    window.updateStatus('该时间段暂无数据', 'info');
                }
                if (map) {
                    map.clearOverlays();
                    currentPolygons = [];
                }
            }
        } else {
            throw new Error(result.message || '加载失败');
        }
    } catch (error) {
        console.error('加载热力图数据失败:', error);
        if (typeof window.updateStatus === 'function') {
            const errorMsg = error.message || '未知错误';
            window.updateStatus(`热力图数据加载失败: ${errorMsg}`, 'error');
        }
        if (map) {
            map.clearOverlays();
            currentPolygons = [];
        }
    }
}

function renderHeatmap(data) {
    if (!map) {
        console.error('地图未初始化');
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('地图未初始化，请刷新页面', 'error');
        }
        return;
    }
    
    if (!data || data.length === 0) {
        if (typeof window.updateStatus === 'function') {
            window.updateStatus('暂无热力图数据', 'info');
        }
        return;
    }
    
    map.clearOverlays();
    currentPolygons = [];
    
    let normalizationBase = null;
    if (typeof window.maxDemandHourTripCount !== 'undefined' && window.maxDemandHourTripCount !== null) {
        normalizationBase = window.maxDemandHourTripCount;
    } else {
        normalizationBase = Math.max(...data.map(item => item.trip_count || 0));
    }
    
    if (!normalizationBase || normalizationBase <= 0) {
        normalizationBase = Math.max(...data.map(item => item.trip_count || 0)) || 1;
    }
    
    let polygonCount = 0;
    let markerCount = 0;
    let errorCount = 0;
    
    data.forEach((item, index) => {
        try {
            if (item.polygon && Array.isArray(item.polygon) && item.polygon.length > 0) {
                const validPoints = [];
                for (const coord of item.polygon) {
                    if (coord && typeof coord.lng === 'number' && typeof coord.lat === 'number' &&
                        !isNaN(coord.lng) && !isNaN(coord.lat) &&
                        coord.lng >= -180 && coord.lng <= 180 &&
                        coord.lat >= -90 && coord.lat <= 90) {
                        const adjustedCoord = applyCoordinateOffset(coord.lng, coord.lat);
                        validPoints.push(new BMap.Point(adjustedCoord.lng, adjustedCoord.lat));
                    }
                }
                
                if (validPoints.length >= 3) {
                    const tripCount = item.trip_count || 0;
                    const demandColor = getDemandColorByTripCount(tripCount, normalizationBase);
                    const polygon = new BMap.Polygon(validPoints, {
                        strokeColor: demandColor,
                        fillColor: demandColor,
                        strokeWeight: 1,
                        strokeOpacity: 0.5,
                        fillOpacity: 0.90
                    });
            
                    const regionName = item.region_name || item.zone_name || '未知区域';
                    const borough = item.borough ? `行政区: ${item.borough}<br>` : '';
                    const locationId = item.location_id ? `LocationID: ${item.location_id}<br>` : '';
                    
                    const infoWindow = new BMap.InfoWindow(
                        `<div style="padding: 10px; min-width: 200px; font-size: 12px;">
                            <strong>${regionName}</strong><br>
                            ${locationId}
                            ${borough}
                            需求指数: ${(item.demand_index || 0).toFixed(2)}<br>
                            行程数: ${item.trip_count || 0}<br>
                            ${item.avg_passengers > 0 ? `平均乘客数: ${item.avg_passengers.toFixed(1)}<br>` : ''}
                            ${item.avg_distance > 0 ? `平均距离: ${item.avg_distance.toFixed(2)} 英里<br>` : ''}
                        </div>`,
                        { width: 250, height: 150 }
                    );
            
                    polygon.addEventListener('click', function() {
                        map.openInfoWindow(infoWindow, polygon.getBounds().getCenter());
                    });
            
                    map.addOverlay(polygon);
                    currentPolygons.push(polygon);
                    polygonCount++;
                } else {
                    console.warn(`区域 ${item.region_id || index} 的多边形坐标无效，使用中心点标记`);
                    if (item.center && typeof item.center.lng === 'number' && typeof item.center.lat === 'number') {
                        const adjustedCenter = applyCoordinateOffset(item.center.lng, item.center.lat);
                        const point = new BMap.Point(adjustedCenter.lng, adjustedCenter.lat);
                        const tripCount = item.trip_count || 0;
                        const marker = createMarker(point, item, tripCount, normalizationBase);
                        map.addOverlay(marker);
                        markerCount++;
                    } else {
                        errorCount++;
                    }
                }
            } else if (item.center && typeof item.center.lng === 'number' && typeof item.center.lat === 'number') {
                const adjustedCenter = applyCoordinateOffset(item.center.lng, item.center.lat);
                const point = new BMap.Point(adjustedCenter.lng, adjustedCenter.lat);
                const tripCount = item.trip_count || 0;
                const marker = createMarker(point, item, tripCount, normalizationBase);
                map.addOverlay(marker);
                markerCount++;
            } else {
                console.warn(`区域 ${item.region_id || index} 缺少有效的坐标数据`);
                errorCount++;
            }
        } catch (error) {
            console.error(`渲染区域 ${item.region_id || index} 时出错:`, error);
            errorCount++;
        }
    });
    
    if (currentPolygons.length > 0) {
        try {
            const bounds = new BMap.Bounds();
            currentPolygons.forEach(polygon => {
                try {
                    const polygonBounds = polygon.getBounds();
                    if (polygonBounds) {
                        bounds.extend(polygonBounds);
                    }
                } catch (e) {
                    console.warn('获取多边形边界失败:', e);
                }
            });
            
            if (bounds.getSouthWest() && bounds.getNorthEast()) {
                map.setViewport([bounds.getSouthWest(), bounds.getNorthEast()]);
            }
        } catch (error) {
            console.warn('调整地图视野失败:', error);
            if (data.length > 0 && data[0].center) {
                const firstPoint = new BMap.Point(data[0].center.lng, data[0].center.lat);
                map.centerAndZoom(firstPoint, 12);
            }
        }
    } else if (markerCount > 0) {
        const firstItem = data.find(item => item.center);
        if (firstItem) {
            const firstPoint = new BMap.Point(firstItem.center.lng, firstItem.center.lat);
            map.centerAndZoom(firstPoint, 12);
        }
    }
    
    const stats = [];
    if (polygonCount > 0) stats.push(`${polygonCount}个多边形区域`);
    if (markerCount > 0) stats.push(`${markerCount}个标记点`);
    if (errorCount > 0) stats.push(`${errorCount}个区域渲染失败`);
    
    console.log(`热力图渲染完成: ${stats.join(', ')}`);
    
    if (typeof window.updateStatus === 'function') {
        const statusMsg = `已渲染 ${polygonCount + markerCount} 个区域${errorCount > 0 ? `，${errorCount}个失败` : ''}`;
        window.updateStatus(statusMsg, errorCount > 0 ? 'warning' : 'success');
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

function getDemandColor(demandIndex, maxDemand = 100) {
    const normalized = maxDemand > 0 ? demandIndex / maxDemand : 0;
    
    if (normalized >= 0.7) {
        return '#d32f2f';
    } else if (normalized >= 0.4) {
        return '#f57c00';
    } else {
        return '#388e3c';
    }
}

function createMarker(point, item, tripCount, normalizationBase) {
    const regionName = item.region_name || item.zone_name || '未知区域';
    const tripCountValue = tripCount || item.trip_count || 0;
    const iconColor = getDemandColorByTripCount(tripCountValue, normalizationBase);
    const normalized = normalizationBase > 0 ? tripCountValue / normalizationBase : 0;
    const iconSize = Math.max(15, Math.min(30, 15 + normalized * 15));
    
    const icon = new BMap.Icon(
        createMarkerIcon(iconColor, iconSize),
        new BMap.Size(iconSize, iconSize),
        { anchor: new BMap.Size(iconSize / 2, iconSize / 2) }
    );
    
    const marker = new BMap.Marker(point, { icon: icon });
    const locationId = item.location_id ? `LocationID: ${item.location_id}<br>` : '';
    const borough = item.borough ? `行政区: ${item.borough}<br>` : '';
    
    const infoWindow = new BMap.InfoWindow(
        `<div style="padding: 10px; font-size: 12px;">
            <strong>${regionName}</strong><br>
            ${locationId}
            ${borough}
            需求指数: ${(item.demand_index || 0).toFixed(2)}<br>
            行程数: ${tripCountValue}<br>
            ${item.avg_passengers > 0 ? `平均乘客数: ${item.avg_passengers.toFixed(1)}<br>` : ''}
            ${item.avg_distance > 0 ? `平均距离: ${item.avg_distance.toFixed(2)} 英里<br>` : ''}
        </div>`,
        { width: 200, height: 150 }
    );
    
    marker.addEventListener('click', function() {
        map.openInfoWindow(infoWindow, point);
    });
    
    return marker;
}

function createMarkerIcon(color, size = 20) {
    const radius = size * 0.4;
    const center = size / 2;
    const svg = `
        <svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}">
            <circle cx="${center}" cy="${center}" r="${radius}" fill="${color}" stroke="white" stroke-width="2" opacity="0.9"/>
        </svg>
    `;
    return 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(svg)));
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
