<template>
  <div class="layout">
    <main>
      <router-view></router-view>
    </main>
  </div>
</template>

<script setup lang="ts"></script>

<style lang="scss" scoped>
.layout {
  display: flex;
  min-width: 1440px;
  // height: 100vh;
  height: 100%;
  background-image: url('@/assets/bgc.png');
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;

  main {
    display: flex;
    flex: 1;
    flex-direction: column;
    width: 0;
    height: 100%;

    .page {
      flex: 1;
      // height: calc(100% - 70px);
      // height: 0;
      // margin: 10px;
      //   background-color: #f5f5f5;
    }
  }
}
</style>
