// Deploy after approved private linked services are configured.
targetScope = 'resourceGroup'
param factoryName string
param sqlLinkedService string
param lakeLinkedService string
resource factory 'Microsoft.DataFactory/factories@2018-06-01' existing = {
  name: factoryName
}
resource source 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'FinanceOutbox'
  properties: {
    type: 'AzureSqlTable'
    linkedServiceName: {
      referenceName: sqlLinkedService
      type: 'LinkedServiceReference'
    }
    typeProperties: {
      schema: 'dbo'
      table: 'finance_outbox'
    }
  }
}
resource sink 'Microsoft.DataFactory/factories/datasets@2018-06-01' = {
  parent: factory
  name: 'FinanceCdcCsv'
  properties: {
    type: 'DelimitedText'
    linkedServiceName: {
      referenceName: lakeLinkedService
      type: 'LinkedServiceReference'
    }
    parameters: {
      batchFolder: { type: 'String' }
    }
    typeProperties: {
      location: {
        type: 'AzureBlobFSLocation'
        fileSystem: 'landing'
        folderPath: {
          type: 'Expression'
          value: '@dataset().batchFolder'
        }
        fileName: 'events.csv'
      }
      columnDelimiter: ','
      firstRowAsHeader: true
      quoteChar: '"'
      escapeChar: '"'
      nullValue: ''
      encodingName: 'UTF-8'
    }
  }
}
resource pipeline 'Microsoft.DataFactory/factories/pipelines@2018-06-01' = {
  parent: factory
  name: 'FinanceOutboxCopy'
  properties: {
    concurrency: 1
    parameters: {
      lower: { type: 'Int' }
      upper: { type: 'Int' }
    }
    activities: [
      {
        name: 'CopyWindow'
        type: 'Copy'
        policy: {
          timeout: '0.00:30:00'
          retry: 0
          secureInput: true
          secureOutput: true
        }
        inputs: [
          { referenceName: source.name, type: 'DatasetReference' }
        ]
        outputs: [
          {
            referenceName: sink.name
            type: 'DatasetReference'
            parameters: {
              batchFolder: {
                type: 'Expression'
                value: '@concat(\'batches/cdc/\', string(pipeline().parameters.lower), \'_\', string(pipeline().parameters.upper))'
              }
            }
          }
        ]
        typeProperties: {
          source: {
            type: 'AzureSqlSource'
            sqlReaderQuery: {
              type: 'Expression'
              value: '@concat(\'SELECT event_id, op, symbol, CONVERT(char(10), trade_date, 23) AS trade_date, close, volume FROM dbo.finance_outbox WHERE event_id > \', string(pipeline().parameters.lower), \' AND event_id <= \', string(pipeline().parameters.upper), \' ORDER BY event_id\')'
            }
          }
          sink: {
            type: 'DelimitedTextSink'
            storeSettings: { type: 'AzureBlobFSWriteSettings' }
            formatSettings: { type: 'DelimitedTextWriteSettings' }
          }
          enableStaging: false
        }
      }
    ]
  }
}
