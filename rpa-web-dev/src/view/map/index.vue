<template>
  <div id="map" ref="mapContainer"></div>
</template>

<script setup lang="ts">
const AMAP_KEY = "b7402ec2437401588507a41dad644ead"; // 高德key
// import { onMounted, onUnmounted, ref } from "vue";
// 1. 从 @antv/l7 导入核心类
import { Scene, PolygonLayer, LineLayer } from "@antv/l7";
import { GaodeMap } from "@antv/l7-maps";
import geoData from "./china.json";

const mapContainer = ref<HTMLDivElement | null>(null);
let scene: Scene;

const mockData = geoData.features.map((feature) => ({
  name: feature.properties.name,
  value: Math.random() * 1000,
}));

// const loadAMap = () => {
//   const script = document.createElement("script");
//   script.type = "text/javascript";
//   script.src =
//     "https://webapi.amap.com/maps?v=1.4.15&key=b7402ec2437401588507a41dad644ead&callback=onLoad"; // 请替换为你的Key
//   script.onload = () => {
//     initMap(); // 地图加载完成后初始化地图
//   };
//   document.head.appendChild(script);
// };
const initMap = () => {
  if (mapContainer.value) {
    scene = new Scene({
      id: mapContainer.value,
      // 3. 实例化 GaodeMap (注意名称变化)
      map: new GaodeMap({
        key: AMAP_KEY, // 别忘了替换你的 Key
        style: "amap://styles/darkblue",
        // style: "dark",
        center: [105, 36],
        zoom: 4,
        pitch: 45,
        showTerrain: true,
        // ...其他配置
        showBuildingBlock: true, // 关闭默认的3D建筑
      }),
      logoVisible: false,
    });

    // 场景加载和图层添加的逻辑完全不需要改变
    scene.on("loaded", () => {
      const processedData = {
        type: "FeatureCollection",
        features: geoData.features.map((feature) => {
          const matchedData = mockData.find(
            (d) => d.name === feature.properties.name
          );
          return {
            ...feature,
            properties: {
              ...feature.properties,
              value: matchedData ? matchedData.value : 0,
            },
          };
        }),
      };

      const polygonLayer = new PolygonLayer({})
        .source(processedData)
        .shape("fill")
        .color("value", [
          "#1A4388",
          "#285A9F",
          "#3772B6",
          "#488BCD",
          "#59A5E3",
          "#6BBFFF",
        ])
        .style({ opacity: 0.8 });
      const glowLineLayer = new LineLayer({ zIndex: 1 })
        .source(processedData)
        .shape("line")
        .color("#00f2ff")
        .size(3)
        .style({ opacity: 0.5, blur: 2 });
      const topLineLayer = new LineLayer({ zIndex: 2 })
        .source(processedData)
        .shape("line")
        .color("white")
        .size(0.5)
        .style({ opacity: 0.6 });
      const highlightLayer = new LineLayer({ zIndex: 3 })
        .source({ type: "FeatureCollection", features: [] })
        .shape("line")
        .color("#fffc00")
        .size(2);
      polygonLayer.on("mousemove", (e) =>
        highlightLayer.setData({
          type: "FeatureCollection",
          features: [e.feature],
        })
      );
      polygonLayer.on("mouseout", () =>
        highlightLayer.setData({ type: "FeatureCollection", features: [] })
      );
      scene.addLayer(polygonLayer);
      scene.addLayer(glowLineLayer);
      scene.addLayer(topLineLayer);
      scene.addLayer(highlightLayer);
    });
  }
};
onMounted(() => {
  initMap();
});

onUnmounted(() => {
  if (scene) {
    scene.destroy();
  }
});
</script>

<style lang="scss" scoped>
/* 确保地图容器铺满整个屏幕 */
html,
body,
#app {
  margin: 0;
  padding: 0;
  width: 100vw;
  height: 100vh;
  overflow: hidden; /* 隐藏滚动条 */
}

#map {
  width: 100%;
  height: 100%;
}
</style>
