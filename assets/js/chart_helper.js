/**
 * ECharts通用初始化工具
 * @param {string} domId 容器id
 * @returns {ECharts实例}
 */
function initChart(domId){
  const myChart = echarts.init(document.getElementById(domId));
  // 窗口大小改变自动重绘图表
  window.addEventListener('resize',()=>{
    myChart.resize();
  })
  return myChart;
}
