import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getModelVersion, generateDataset, trainModel } from '../api/model'
import { getAdminKey } from '../api/client'
import toast from 'react-hot-toast'
import { Database, Play, RefreshCw } from 'lucide-react'

const AdminPage = () => {
  const queryClient = useQueryClient()
  const adminKey = getAdminKey()

  const { data: modelInfo, isLoading } = useQuery({
    queryKey: ['model-version'],
    queryFn: () => getModelVersion(adminKey),
  })

  const generateMutation = useMutation({
    mutationFn: () => generateDataset(true, adminKey),
    onSuccess: () => {
      toast.success('Dataset generation started')
      queryClient.invalidateQueries({ queryKey: ['model-version'] })
    },
    onError: () => {
      toast.error('Failed to generate dataset')
    },
  })

  const trainMutation = useMutation({
    mutationFn: () => trainModel(adminKey),
    onSuccess: () => {
      toast.success('Model training started')
      queryClient.invalidateQueries({ queryKey: ['model-version'] })
    },
    onError: () => {
      toast.error('Failed to train model')
    },
  })

  return (
    <div className="space-y-6">
      <div className="card">
        <h2 className="text-2xl font-bold mb-6">Model & Admin</h2>

        {/* Model Version Info */}
        {isLoading ? (
          <p>Loading model information...</p>
        ) : modelInfo ? (
          <div className="space-y-4">
            <div>
              <h3 className="font-semibold mb-2">Current Model Version</h3>
              <p className="text-sm text-gray-600">Version: {modelInfo.version || 'N/A'}</p>
              {modelInfo.created_at && (
                <p className="text-sm text-gray-600">
                  Created: {new Date(modelInfo.created_at).toLocaleString()}
                </p>
              )}
            </div>

            {modelInfo.train_samples && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                  <p className="text-sm text-gray-500">Train Samples</p>
                  <p className="text-lg font-semibold">{modelInfo.train_samples.toLocaleString()}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Val Samples</p>
                  <p className="text-lg font-semibold">{modelInfo.val_samples?.toLocaleString() || 'N/A'}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Test Samples</p>
                  <p className="text-lg font-semibold">{modelInfo.test_samples?.toLocaleString() || 'N/A'}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Depth RMSE (Test)</p>
                  <p className="text-lg font-semibold">{modelInfo.depth_rmse_test?.toFixed(4) || 'N/A'}</p>
                </div>
              </div>
            )}

            {modelInfo.flood_auc_test && (
              <div>
                <p className="text-sm text-gray-500">Flood AUC (Test)</p>
                <p className="text-lg font-semibold">{modelInfo.flood_auc_test.toFixed(4)}</p>
              </div>
            )}
          </div>
        ) : (
          <p className="text-gray-500">No model information available</p>
        )}
      </div>

      {/* Admin Actions */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Admin Actions</h3>
        <div className="space-y-4">
          <button
            onClick={() => generateMutation.mutate()}
            disabled={generateMutation.isPending}
            className="btn-primary w-full flex items-center justify-center gap-2"
          >
            <Database className="w-5 h-5" />
            {generateMutation.isPending ? 'Generating...' : 'Generate Dataset'}
          </button>

          <button
            onClick={() => trainMutation.mutate()}
            disabled={trainMutation.isPending}
            className="btn-primary w-full flex items-center justify-center gap-2"
          >
            <Play className="w-5 h-5" />
            {trainMutation.isPending ? 'Training...' : 'Train Model'}
          </button>

          <button
            onClick={() => queryClient.invalidateQueries({ queryKey: ['model-version'] })}
            className="btn-secondary w-full flex items-center justify-center gap-2"
          >
            <RefreshCw className="w-5 h-5" />
            Refresh Model Info
          </button>
        </div>
      </div>

      {/* Log Area */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Server Responses</h3>
        <div className="bg-gray-50 rounded p-4 font-mono text-sm max-h-64 overflow-y-auto">
          {generateMutation.isSuccess && (
            <div className="text-green-600 mb-2">
              [SUCCESS] Dataset generation: {JSON.stringify(generateMutation.data)}
            </div>
          )}
          {generateMutation.isError && (
            <div className="text-red-600 mb-2">
              [ERROR] Dataset generation failed
            </div>
          )}
          {trainMutation.isSuccess && (
            <div className="text-green-600 mb-2">
              [SUCCESS] Model training: {JSON.stringify(trainMutation.data)}
            </div>
          )}
          {trainMutation.isError && (
            <div className="text-red-600 mb-2">
              [ERROR] Model training failed
            </div>
          )}
          {!generateMutation.isSuccess && !trainMutation.isSuccess && (
            <div className="text-gray-500">No recent actions</div>
          )}
        </div>
      </div>
    </div>
  )
}

export default AdminPage



