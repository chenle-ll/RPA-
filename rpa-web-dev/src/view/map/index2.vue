<!-- components/L7Map.vue -->
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { Scene, PointLayer } from "@antv/l7";
import { GaodeMap } from "@antv/l7-maps";

const mapContainer = ref<HTMLElement | null>(null);

onMounted(() => {
  if (!mapContainer.value) return;

  const scene = new Scene({
    id: mapContainer.value,
    map: new GaodeMap({
      token: "b7402ec2437401588507a41dad644ead", // 从环境变量读取
      center: [116.4, 39.9], // 北京坐标
      zoom: 10,
      style: "light", // 可选样式: normal/dark/light
    }),
    logoVisible: false, // 隐藏L7 logo
  });

  // 添加数据层（示例）
  scene.on("loaded", () => {
    const layer = new PointLayer()
      .source({
        type: "FeatureCollection",
        features: [
          {
            type: "Feature",
            properties: {},
            geometry: { type: "Point", coordinates: [116.4, 39.9] },
          },
        ],
      })
      .shape("circle")
      .size(15)
      .color("#f00");

    scene.addLayer(layer);
  });

  // 组件卸载时销毁
  onUnmounted(() => scene.destroy());
});
</script>

<template>
  <div
    ref="mapContainer"
    class="l7-container"
    style="height: 600px; position: relative"
  />
</template>

<style>
/* 修复地图容器溢出问题 */
.l7-container > div {
  inset: 0 !important;
}
</style>
