<template>
  <div class="shudu">
    <h1>随机生成数独</h1>
    <button @click="generateSudoku">生成数独</button>
    <div class="sudoku-grid">
      <div v-for="(row, rowIndex) in sudoku" :key="rowIndex" class="sudoku-row">
        <div v-for="(num, colIndex) in row" :key="colIndex" class="sudoku-cell">
          {{ num === 0 ? "" : num }}
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";

export default defineComponent({
  data() {
    return {
      sudoku: Array.from({ length: 9 }, () => Array<number>(9).fill(0)),
    };
  },
  methods: {
    generateSudoku(): void {
      // 实现数独生成逻辑
      this.sudoku = this.createSudoku();
    },
    createSudoku(): number[][] {
      const board: number[][] = Array.from({ length: 9 }, () =>
        Array<number>(9).fill(0)
      );
      this.fillBoard(board);
      return board;
    },
    fillBoard(board: number[][]): boolean {
      // 使用简单的回溯算法填充数独
      for (let row = 0; row < 9; row++) {
        for (let col = 0; col < 9; col++) {
          if (board[row][col] === 0) {
            const numbers = this.shuffleArray([1, 2, 3, 4, 5, 6, 7, 8, 9]);
            for (let num of numbers) {
              if (this.isValid(board, row, col, num)) {
                board[row][col] = num;
                if (this.fillBoard(board)) {
                  return true;
                }
                board[row][col] = 0; // 回溯
              }
            }
            return false; // 如果没有可填的数字
          }
        }
      }
      return true; // 完成
    },
    isValid(board: number[][], row: number, col: number, num: number): boolean {
      for (let i = 0; i < 9; i++) {
        if (
          board[row][i] === num ||
          board[i][col] === num ||
          board[3 * Math.floor(row / 3) + Math.floor(i / 3)][
            3 * Math.floor(col / 3) + (i % 3)
          ] === num
        ) {
          return false;
        }
      }
      return true;
    },
    shuffleArray(array: number[]): number[] {
      for (let i = array.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [array[i], array[j]] = [array[j], array[i]];
      }
      return array;
    },
  },
});
</script>

<style>
.shudu {
  text-align: center;
}
.sudoku-grid {
  display: grid;
  grid-template-columns: repeat(9, 30px);
  grid-gap: 2px;
  justify-self: center;
  margin-top: 10px;
}
.sudoku-row {
  display: contents;
}
.sudoku-cell {
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid black;
  font-size: 20px;
}
</style>
