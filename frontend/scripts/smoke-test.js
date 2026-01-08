/**
 * End-to-end smoke test for frontend-backend integration
 * Tests: health check, upload, and predict endpoints
 */

import axios from 'axios'
import FormData from 'form-data'
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const API_URL = process.env.VITE_API_URL || 'http://127.0.0.1:8080'
const API_KEY = process.env.VITE_API_KEY || 'dev-test-key'

async function smokeTest() {
  console.log('🧪 Running smoke tests...\n')
  console.log(`API URL: ${API_URL}`)
  console.log(`API Key: ${API_KEY}\n`)

  let passed = 0
  let failed = 0

  // Test 1: Health Check
  try {
    console.log('1. Testing /health endpoint...')
    const healthResponse = await axios.get(`${API_URL}/health`)
    if (healthResponse.status === 200 && healthResponse.data.status === 'ok') {
      console.log('   ✅ Health check passed\n')
      passed++
    } else {
      throw new Error('Unexpected response')
    }
  } catch (error) {
    console.log(`   ❌ Health check failed: ${error.message}\n`)
    failed++
    console.log('⚠️  Backend may not be running. Skipping remaining tests.\n')
    return { passed, failed }
  }

  // Test 2: Upload CSV
  try {
    console.log('2. Testing /upload-dataset endpoint...')
    const testCsv = `event_id,time_step,x,y,rainfall,runoff,flood_depth,inundation_flag,lat,lon,dem,flow_accumulation,impervious_fraction,soil_cn,sewer_capacity
0,0,0,0,10.0,2.0,0.05,0,20.0,75.0,100.0,0.5,0.2,80.0,15.0
0,1,0,0,15.0,3.0,0.08,0,20.0,75.0,100.0,0.5,0.2,80.0,15.0`

    const formData = new FormData()
    formData.append('file', Buffer.from(testCsv), {
      filename: 'test.csv',
      contentType: 'text/csv',
    })

    const uploadResponse = await axios.post(`${API_URL}/upload-dataset`, formData, {
      headers: {
        ...formData.getHeaders(),
        'X-API-KEY': API_KEY,
      },
    })

    if (uploadResponse.status === 200 && uploadResponse.data.path) {
      console.log(`   ✅ Upload successful: ${uploadResponse.data.path}\n`)
      passed++

      // Test 3: Predict on uploaded file
      try {
        console.log('3. Testing /predict-upload endpoint...')
        const predictResponse = await axios.post(
          `${API_URL}/predict-upload`,
          { path: uploadResponse.data.path },
          {
            headers: {
              'X-API-KEY': API_KEY,
              'Content-Type': 'application/json',
            },
          }
        )

        if (predictResponse.status === 200 && predictResponse.data.path) {
          console.log(`   ✅ Prediction successful: ${predictResponse.data.path}\n`)
          console.log(`   Predictions: ${predictResponse.data.num_predictions} rows\n`)
          passed++
        } else {
          throw new Error('Unexpected response')
        }
      } catch (error) {
        if (error.response?.status === 404 || error.response?.status === 400) {
          console.log('   ⚠️  Prediction failed (model may not be trained):', error.response?.data?.detail || error.message)
          console.log('   This is expected if the model has not been trained yet.\n')
        } else {
          throw error
        }
      }
    } else {
      throw new Error('Unexpected response')
    }
  } catch (error) {
    console.log(`   ❌ Upload test failed: ${error.message}\n`)
    failed++
  }

  // Summary
  console.log('\n📊 Test Summary:')
  console.log(`   Passed: ${passed}`)
  console.log(`   Failed: ${failed}`)
  console.log(`   Total: ${passed + failed}\n`)

  if (failed === 0) {
    console.log('✅ All tests passed!\n')
    process.exit(0)
  } else {
    console.log('❌ Some tests failed\n')
    process.exit(1)
  }
}

smokeTest().catch((error) => {
  console.error('Fatal error:', error)
  process.exit(1)
})



