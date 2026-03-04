<template>
  <div class="mobile">
    <div class="container">
      <h2>🐶 어떤 동물을 찾으세요? 🐱</h2>
      <div class="carmera-wrap">
        <label for="camera-input" class="filming-wrap">
          <h3>사진 촬영</h3>
          <input
            type="file"
            id="camera-input"
            accept="image/*"
            capture="environment"
            @change="handleImage"
          />
        </label>
        <label for="file" class="gallery-wrap">
          <h3>갤러리</h3>
          <input type="file" id="file" @change="handleImage">
        </label>
      </div>
    </div>
    <div v-if="ResultUrl" class="preview-wrap">
      <img :src="ResultUrl" alt="결과과 이미지"/>
      <div v-if="breedDetails.length" class="breed-info">
        <div v-for="(breed, index) in breedDetails" :key="index" class="breed-card">
          <h4>{{ breed.name }}</h4>
          <ul>
            <li v-for="(value, key) in breed.data" :key="key">
              <strong>{{ key }}:</strong> {{ value }}
            </li>
          </ul>
        </div>
      </div>
    </div>
    <div v-if="!ResultUrl && previewUrl" class="preview-wrap">
      <img :src="previewUrl" alt="선택한 이미지"/>
      <p>결과를 기다리는 중입니다 ...</p>
    </div>
  </div>
</template>

<style lang="scss">
@import "@/scss/app";
</style>

<script setup>
import { ref } from 'vue'
import Confirm from '@/api/main'
import dogData from '@/assets/json/dog.json'
import catData from '@/assets/json/cat.json'

const previewUrl = ref('')
const ResultUrl = ref('')
const breeds = ref([])
const breedDetails = ref([])

const handleImage = (event) => {
  const file = event.target.files[0]
  if (file) {
    previewUrl.value = URL.createObjectURL(file)

    const formData = new FormData();
    formData.append("file", file);

    Confirm.confirm(formData)
    .then((res) => {
        ResultUrl.value = "http://localhost:8080"+res.data.result_image
        breeds.value = res.data.breeds

        breedDetails.value = breeds.value.map((breed) => {
          const dogInfo = dogData[breed]
          const catInfo = catData[breed]

          return {
            name: dogInfo ? "🐶" + breed : "🐱" + breed,
            data: dogInfo || catInfo || null
          }
        }).filter((item) => item.data !== null)

    }).catch((err) => {
      alert(err)
    })
  }
}
</script>
